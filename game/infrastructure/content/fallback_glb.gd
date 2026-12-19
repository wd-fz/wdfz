extends RefCounted
## Restore byte-identical GLB data for the normal Godot glTF loader.

const MARKER := 0x31464457 # WDF1
const ZSTD := 0x315a4457 # WDZ1
const FRAME_SIZE := 44
const MAX_FRAME_BYTES := 64 * 1024 * 1024
const HEADER_SIZE := 12
const ENTRY_SIZE := 40
const CHUNKS := "res://assets/packed_fallback/"


static func _sha256(data: PackedByteArray) -> PackedByteArray:
	var hash := HashingContext.new()
	hash.start(HashingContext.HASH_SHA256)
	hash.update(data)
	return hash.finish()


static func _unpack(data: PackedByteArray) -> PackedByteArray:
	if data.size() < 4 or data.decode_u32(0) != ZSTD: return data
	if data.size() <= FRAME_SIZE: return PackedByteArray()
	var length := data.decode_u32(8)
	if length <= data.size() or length > MAX_FRAME_BYTES: return PackedByteArray()
	var raw := data.slice(FRAME_SIZE).decompress(length, FileAccess.COMPRESSION_ZSTD)
	if raw.size() != length or raw.decode_u32(0) != data.decode_u32(4): return PackedByteArray()
	if _sha256(raw) != data.slice(12, FRAME_SIZE): return PackedByteArray()
	return raw


static func read(path: String) -> PackedByteArray:
	var stored := _unpack(FileAccess.get_file_as_bytes(path))
	if stored.size() < 4 or stored.decode_u32(0) != MARKER:
		return stored
	if stored.size() < HEADER_SIZE: return PackedByteArray()
	var length := stored.decode_u32(4)
	var count := stored.decode_u32(8)
	var stored_at := HEADER_SIZE + count * ENTRY_SIZE
	if count == 0 or stored_at > stored.size(): return PackedByteArray()

	var original := PackedByteArray()
	for i in count:
		var entry_at := HEADER_SIZE + i * ENTRY_SIZE
		var start := stored.decode_u32(entry_at)
		var size := stored.decode_u32(entry_at + 4)
		var kept := start - original.size()
		if kept < 0 or size == 0 or start + size > length or stored_at + kept > stored.size():
			return PackedByteArray()
		original.append_array(stored.slice(stored_at, stored_at + kept))
		stored_at += kept
		var digest := stored.slice(entry_at + 8, entry_at + ENTRY_SIZE)
		var chunk := FileAccess.get_file_as_bytes(CHUNKS + digest.hex_encode() + ".bin")
		# Raw geometry can have any prefix, including WDZ1. Frames always shrink.
		if chunk.size() < size: chunk = _unpack(chunk)
		if chunk.size() != size or _sha256(chunk) != digest: return PackedByteArray()
		original.append_array(chunk)
	original.append_array(stored.slice(stored_at))
	if original.size() != length or original.slice(0, 4).get_string_from_ascii() != "glTF":
		return PackedByteArray()
	return original
