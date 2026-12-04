const std = @import("std");
extern "c" fn read(fd: c_int, buf: [*]u8, count: usize) isize;
extern "c" fn write(fd: c_int, buf: [*]const u8, count: usize) isize;
pub fn main() u8 {
    var b: [8]u8 = undefined;
    if (read(0, &b, 8) != 8) return 74;
    const n = std.mem.readInt(u64, &b, .little);
    var i: u64 = 0;
    var x: u64 = 1;
    var t: u64 = 0;
    const branch = @import("build_options").branch;
    if (branch) {
        while (i < n) : (i += 1) {
            x = x *% 2862933555777941757 +% 3037000493;
            if (x < 9223372036854775808) { t +%= x; } else { t ^= x; }
        }
    } else {
        while (i < n) : (i += 1) { x = (x ^ i) *% 6364136223846793005 +% 1; }
        t = x;
    }
    std.mem.writeInt(u64, &b, t, .little);
    return if (write(1, &b, 8) == 8) 0 else 74;
}
