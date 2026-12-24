"use strict";
// Plays the game's voices in a browser. The engine hands every voice to the page as a decoded recording, but
// its own player loses the way to the speakers once buses are added at run time, leaves out all bus effects
// and voice filters, copies the recording for each play, never lets go of one, and restarts a loop late and
// in the wrong place. This one stands in for it: tools/web/build.py has the engine's audio start-up call
// attach(), and game/presentation/audio/web_sound.gd says what the effects are set to.
globalThis.campusSound = (() => {
  const KEEP = 96e6;     // bytes of decoded recordings to hold on to
  const SOFT = 0.008;    // seconds a level takes to follow, so that nothing clicks
  let audio, ctx, held = 0, buses = [];

  const linear = db => 10 ** (db / 20);
  function put(param, value, at_once = false) {
    if (param.goal === value || !Number.isFinite(value)) return;
    param.goal = value;
    if (at_once) param.value = value; else param.setTargetAtTime(value, ctx.currentTime, SOFT);
  }
  const stereo = {channelCount: 2, channelCountMode: "explicit"};

  // ---- recordings ----

  class Recording {
    constructor(id, buffer, looped, fold) {
      const rate = buffer.sampleRate, sides = [buffer.getChannelData(0), buffer.getChannelData(1)];
      const over = looped ? Math.min(fold * rate, buffer.length >> 1) : 0, length = buffer.length - over;
      // The end of a shortened loop is laid over its beginning, so that it runs on without a seam.
      for (const side of sides) {
        for (let i = 0; i < over; i++) side[i] = side[i] * Math.sqrt(i / over) + side[length + i] * Math.sqrt(1 - i / over);
        // The engine's decoder starts with up to three empty samples, a tick each time a whole loop comes round.
        if (looped && !over) for (let i = 0, last = side.at(-1); i < 3; i++) side[i] = last + (side[3] - last) * (i + 1) / 4;
      }
      const one = sides[0].every((v, i) => v === sides[1][i]);
      this.buffer = new AudioBuffer({numberOfChannels: one ? 1 : 2, length, sampleRate: rate});
      for (let i = 0; i < this.buffer.numberOfChannels; i++) this.buffer.copyToChannel(sides[i].subarray(0, length), i);
      Object.assign(this, {id, looped, voices: 0, bytes: length * 4 * this.buffer.numberOfChannels});
      held += this.bytes;
    }
    clear() {
      if (audio.samples.delete(this.id)) held -= this.bytes;
    }
  }

  function register({id, audioBuffer}, {loopMode, loopBegin}) {
    audio.samples.get(id)?.clear();
    const made = new Recording(id, audioBuffer, loopMode !== "disabled", loopBegin);
    audio.samples.set(id, made);
    // The engine decodes a recording again if it is asked for one that has gone.
    for (const old of [...audio.samples.values()]) {
      if (held <= KEEP) break;
      if (old !== made && !old.voices) old.clear();
    }
    return made;
  }

  // ---- voices: recording → shelf (walls, distance, behind) → each ear's level → bus ----

  class Voice {
    constructor(id, recording, bus, {offset, volume, pitchScale}) {
      Object.assign(this, {id, recording, pitch: pitchScale, offset: offset % recording.buffer.duration, since: null, paused: false, sends: new Map()});
      this.shelf = new BiquadFilterNode(ctx, {type: "highshelf", gain: 0, ...stereo});
      this.load();
      // Oldest first: this one was used last.
      audio.samples.delete(recording.id);
      audio.samples.set(recording.id, recording);
      recording.voices++;
      // A voice in space is started silent and told its level a moment later. Starting it then keeps its attack.
      if (volume.some(v => v > 0)) this.levels([bus], volume);
    }
    load() {
      this.source = new AudioBufferSourceNode(ctx, {buffer: this.recording.buffer, loop: this.recording.looped, playbackRate: this.pitch});
      this.door = new GainNode(ctx);
      this.source.connect(this.door).connect(this.shelf);
      this.source.onended = () => this.finish();
    }
    begin() {
      if (this.since !== null || this.paused) return;
      this.since = ctx.currentTime;
      this.source.start(0, this.offset);
    }
    getPlaybackPosition() {
      return this.since === null ? this.offset : (this.offset + (ctx.currentTime - this.since) * this.pitch) % this.recording.buffer.duration;
    }
    setPitch(pitch) {
      this.offset = this.getPlaybackPosition();
      if (this.since !== null) this.since = ctx.currentTime;
      this.source.playbackRate.value = this.pitch = pitch;
    }
    levels(at, volumes) {
      for (const [bus, send] of this.sends) if (!at.includes(bus)) send.ears.forEach(ear => put(ear.gain, 0));
      at.forEach((bus, i) => {
        const fresh = !this.sends.has(bus);
        if (fresh) this.sends.set(bus, this.send(bus));
        this.sends.get(bus).ears.forEach((ear, side) => put(ear.gain, volumes[8 * i + side], fresh && this.since === null));
      });
      this.begin();
    }
    send(bus) {
      const split = new ChannelSplitterNode(ctx, {numberOfOutputs: 2}), join = new ChannelMergerNode(ctx, {numberOfInputs: 2});
      const ears = [0, 1].map(side => new GainNode(ctx, {gain: 0}));
      this.shelf.connect(split);
      ears.forEach((ear, side) => split.connect(ear, side).connect(join, 0, side));
      join.connect(bus.in);
      return {ears, join};
    }
    pause(on) {
      if (on === this.paused) return;
      if (on) {
        this.offset = this.getPlaybackPosition();
        this.source.onended = null;
        this.close();
        this.since = null;
      }
      this.paused = on;
      if (!on) { this.load(); if (this.sends.size) this.begin(); }
    }
    close() {
      put(this.door.gain, 0);
      if (this.since !== null) this.source.stop(ctx.currentTime + 6 * SOFT);
    }
    stop() {
      this.close();
      this.finish(6 * SOFT);
    }
    finish(after = 0) {
      if (audio.sampleNodes.get(this.id) !== this) return;
      this.recording.voices--;
      setTimeout(() => this.sends.forEach(send => send.join.disconnect()), after * 1000 + 50);
      audio.deleteSampleNode(this.id);      // tells the engine
    }
  }

  // ---- buses: in → effects → level → the next bus ----

  class Bus {
    constructor() {
      this.in = new GainNode(ctx, stereo);
      this.out = new GainNode(ctx);
      Object.assign(this, {db: 0, quiet: false, chain: [], next: ctx.destination});
      this.in.connect(this.out).connect(this.next);
    }
    to(node) {
      this.out.disconnect(this.next);
      this.out.connect(this.next = node);
    }
    level(change) {
      Object.assign(this, change);
      put(this.out.gain, this.quiet ? 0 : linear(this.db));
    }
    effects(wanted) {
      if (wanted.map(e => e.kind).join() !== this.chain.map(e => e.kind).join()) {
        for (const node of [this.in, ...this.chain.map(e => e.last)]) node.disconnect();
        this.chain = wanted.map(({kind}) => ({kind, ...EFFECTS[kind]()}));
        let from = this.in;
        for (const {first, last} of this.chain) { from.connect(first); from = last; }
        from.connect(this.out);
      }
      wanted.forEach((e, i) => this.chain[i].set?.(e));
    }
  }

  function settle(press, {threshold, ratio, attack, release}) {
    press.threshold.value = threshold; press.ratio.value = ratio; press.attack.value = attack; press.release.value = release;
  }

  const EFFECTS = {
    low_pass() {
      const filter = new BiquadFilterNode(ctx, {type: "lowpass"});
      return {first: filter, last: filter, set({hz, q_db}) { filter.Q.value = q_db; put(filter.frequency, hz ?? ctx.sampleRate / 2); }};
    },
    // The browser's compressor turns everything up by a share of what it takes away; that is undone after it.
    compress() {
      const press = new DynamicsCompressorNode(ctx, {knee: 0}), trim = new GainNode(ctx);
      press.connect(trim);
      return {first: press, last: trim, set({after_db = 0, ...curve}) {
        settle(press, curve);
        trim.gain.value = linear(0.6 * curve.threshold * (1 - 1 / curve.ratio) + after_db);
      }};
    },
    // Quieter while another bus is loud. The browser cannot listen to one bus and turn down another, so a
    // compressor that nobody hears listens, and its reading is copied.
    give_way() {
      const level = new GainNode(ctx), press = new DynamicsCompressorNode(ctx, {knee: 0}), nowhere = new GainNode(ctx, {gain: 0});
      press.connect(nowhere).connect(ctx.destination);
      setInterval(() => level.gain.setTargetAtTime(linear(press.reduction), ctx.currentTime, 0.02), 30);
      let heard;
      return {first: level, last: level, set({to, ...curve}) {
        if (heard !== to) { heard = to; buses[to]?.out.connect(press); }
        settle(press, curve);
      }};
    },
    // The far ear hears a sound later and without its top. The engine's low-pass has one pole; this one,
    // which can be turned while it plays, has a second three octaves above it.
    ears() {
      const split = new ChannelSplitterNode(ctx, {numberOfOutputs: 2}), join = new ChannelMergerNode(ctx, {numberOfInputs: 2});
      const sides = [0, 1].map(side => {
        const late = new DelayNode(ctx, {maxDelayTime: 0.01}), top = new BiquadFilterNode(ctx, {type: "lowpass", Q: 20 * Math.log10(0.3)});
        split.connect(late, side).connect(top).connect(join, 0, side);
        return {late: late.delayTime, top: top.frequency};
      });
      return {first: split, last: join, turn(ms, hz, at_once) {
        sides.forEach(({late, top}, side) => {
          put(late, Math.round(ms[side] / 1000 * ctx.sampleRate) / ctx.sampleRate, at_once);
          put(top, Math.min(3 * hz[side], ctx.sampleRate / 2), at_once);
        });
      }};
    },
    // A room keeps ringing in its own convolver after the player has walked into the next one.
    room() {
      const first = new GainNode(ctx, stereo), last = new GainNode(ctx), rooms = new Map();
      return {first, last, set(room) {
        const key = JSON.stringify(room);
        if (!rooms.has(key)) {
          const door = new GainNode(ctx, {gain: 0}), answer = new ConvolverNode(ctx, {disableNormalization: true});
          first.connect(door).connect(answer).connect(last);
          rooms.set(key, door);
          ring(room, sides => {
            const buffer = new AudioBuffer({numberOfChannels: 2, length: sides[0].length, sampleRate: ctx.sampleRate});
            sides.forEach((side, i) => buffer.copyToChannel(side, i));
            answer.buffer = buffer;
          });
        }
        for (const [other, door] of rooms) put(door.gain, other === key ? 1 : 0);
      }};
    },
  };

  // A room's answer takes a tenth of a second to work out: on a thread of its own.
  function ring(room, done) {
    const source = `onmessage = ({data}) => postMessage((${tail})(...data))`;
    const place = URL.createObjectURL(new Blob([source], {type: "text/javascript"})), worker = new Worker(place);
    worker.onmessage = ({data}) => { done(data); worker.terminate(); URL.revokeObjectURL(place); };
    worker.postMessage([room, ctx.sampleRate]);
  }

  // The engine's reverb answering one click: servers/audio/effects/reverb_filter.cpp of Godot 4.7.2.
  function tail({size, damp, pre, hipass, echo}, rate) {
    const COMBS = [0.025306122448979593, 0.026938775510204082, 0.028956916099773241, 0.03074829931972789,
      0.032244897959183672, 0.03380952380952381, 0.035306122448979592, 0.036666666666666667];
    const PASSES = [0.0051020408163265302, 0.007732426303854875, 0.01, 0.012607709750566893];
    const frames = Math.round(3.5 * rate), fade = Math.round(0.4 * rate);
    const back = 0.7 + 0.28 * size, dull = Math.exp(-2 * Math.PI * (damp / 2 + 0.5) ** 2 * 10000 / rate);
    const pole = Math.exp(-2 * Math.PI * hipass * 6000 / rate), apart = Math.max(10, Math.round(pre / 1000 * rate));
    return [0, Math.round(0.000521 * rate)].map(spread => {
      const click = new Float32Array(frames), out = new Float32Array(frames);
      for (let i = 0, v = 1; i < frames && v > 1e-6; i += apart, v *= echo) click[i] = v;
      for (let i = 0, was = 0, y = 0; i < frames; i++) { const x = click[i]; click[i] = y = (1 + pole) / 2 * (x - was) + pole * y; was = x; }
      for (const s of COMBS) {
        const line = new Float32Array(Math.round(s * rate) + spread);
        for (let i = 0, at = 0, low = 0; i < frames; i++) {
          low = line[at] * back * (1 - dull) + low * dull;
          line[at] = click[i] + low;
          out[i] += low;
          if (++at === line.length) at = 0;
        }
      }
      for (const s of PASSES) {
        const line = new Float32Array(Math.round(s * rate) + spread);
        for (let i = 0, at = 0; i < frames; i++) {
          const was = line[at];
          line[at] = 0.7 * was + out[i];
          out[i] = was - 0.7 * line[at];
          if (++at === line.length) at = 0;
        }
      }
      return out.map((v, i) => v * 0.6 * Math.min(1, (frames - i) / fade));
    });
  }

  // ---- what the engine calls ----

  function attach(engine) {
    audio = engine;
    ctx = engine.ctx;
    buses = [];
    const voice = id => engine.sampleNodes.get(id);
    engine.Sample.create = register;
    Object.assign(engine, {
      start_sample(id, recording, bus, options) {
        voice(id)?.stop();
        if (engine.samples.has(recording)) engine.sampleNodes.set(id, new Voice(id, engine.samples.get(recording), buses[bus] ?? buses[0], options));
      },
      stop_sample: id => voice(id)?.stop(),
      sample_set_pause: (id, on) => voice(id)?.pause(on),
      update_sample_pitch_scale: (id, pitch) => voice(id)?.setPitch(pitch),
      sample_set_volumes_linear: (id, at, volumes) => voice(id)?.levels(at.map(i => buses[i] ?? buses[0]), volumes),
      set_sample_bus_count(count) {
        while (buses.length > count) buses.pop().out.disconnect();
        while (buses.length < count) engine.add_sample_bus(-1);
      },
      add_sample_bus(at) {
        const bus = new Bus();
        if (buses.length) bus.to(buses[0].in);
        buses.splice(at < 0 ? buses.length : at, 0, bus);      // -1 is the engine's word for the end
      },
      remove_sample_bus: at => buses.splice(at, 1)[0]?.out.disconnect(),
      move_sample_bus: (from, to) => buses.splice(to < 0 ? buses.length : to, 0, ...buses.splice(from, 1)),
      set_sample_bus_send: (bus, to) => { if (bus > 0) buses[bus]?.to((buses[to] ?? buses[0]).in); },
      set_sample_bus_volume_db: (bus, db) => buses[bus]?.level({db}),
      set_sample_bus_mute: (bus, quiet) => buses[bus]?.level({quiet}),
      set_sample_bus_solo() {},
    });
    // A hidden tab stops the game; its loops must not play on.
    document.addEventListener("visibilitychange", () => (document.hidden ? ctx.suspend() : ctx.resume()).catch(() => {}));
  }

  return {
    attach,
    // ---- what the game says ----
    effects: (bus, wanted) => buses[bus]?.effects(JSON.parse(wanted)),
    ears: (bus, ms_left, ms_right, hz_left, hz_right, at_once) => buses[bus]?.chain[0]?.turn([ms_left, ms_right], [hz_left, hz_right], at_once),
    shelf(id, db, hz) {
      const voice = audio?.sampleNodes.get(id);
      if (!voice) return;
      put(voice.shelf.gain, db, voice.since === null);
      put(voice.shelf.frequency, hz, voice.since === null);
    },
    state: () => ({held, recordings: audio?.samples.size ?? 0, voices: audio?.sampleNodes.size ?? 0, buses: buses.length}),
  };
})();
