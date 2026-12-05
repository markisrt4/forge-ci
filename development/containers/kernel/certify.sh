#!/usr/bin/env bash
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
gcc-14 -dumpversion | grep -E '^14(\.|$)'
aarch64-linux-gnu-gcc-14 -dumpversion | grep -E '^14(\.|$)'
test "$(aarch64-linux-gnu-gcc-14 -dumpmachine)" = aarch64-linux-gnu
printf 'int main(void) { return 0; }\n' > host.c
gcc-14 host.c -o host
./host
printf 'void kernel_probe(void) {}\n' > target.c
aarch64-linux-gnu-gcc-14 -ffreestanding -c target.c -o target.o
aarch64-linux-gnu-readelf -h target.o | grep 'AArch64'
printf '/dts-v1/; / { compatible = "forge,probe"; };\n' > probe.dts
dtc -I dts -O dtb -o probe.dtb probe.dts
test -s probe.dtb
for tool in make bc bison flex openssl pahole cpio rsync modinfo dpkg-buildpackage fakeroot ccache; do
    command -v "$tool"
done
