extends RefCounted
## Restore byte-identical GLB data for the normal Godot glTF loader.

const MARKER := 0x31464457 # WDF1
const HEADER_SIZE := 12
const ENTRY_SIZE := 40
const CHUNKS := "res://assets/packed_fallback/"


static func read(path: String) -> PackedByteArray:
	var stored := FileAccess.get_file_as_bytes(path)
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
		var image := FileAccess.get_file_as_bytes(CHUNKS + digest.hex_encode() + ".bin")
		if image.size() != size: return PackedByteArray()
		var hash := HashingContext.new()
		hash.start(HashingContext.HASH_SHA256)
		hash.update(image)
		if hash.finish() != digest: return PackedByteArray()
		original.append_array(image)
	original.append_array(stored.slice(stored_at))
	if original.size() != length or original.slice(0, 4).get_string_from_ascii() != "glTF":
		return PackedByteArray()
	return original
