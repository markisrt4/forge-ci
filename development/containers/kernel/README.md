# Linux kernel builder

Generic Debian 13 amd64 build environment for ARM64 Linux kernels. GCC 14
is selected explicitly for both host and target tools. The image does not
contain board source, patches, configuration, credentials or deployment logic.

Feature pushes certify the toolchain without publishing. Dispatch the image
workflow on the default branch to publish the exact certified image to GHCR.
Use its recorded digest for consumer builds, not a mutable tag. The base
image and apt package revisions are not yet locked; digest-pinned consumption
is repeatable, but rebuilding the Containerfile is not bit-reproducible.

Example, with a prepared kernel source tree and output directory containing
the board's .config:

```bash
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$SOURCE:/source:ro" -v "$OUTPUT:/output" \
  "$KERNEL_IMAGE" make -C /source O=/output ARCH=arm64 \
  CROSS_COMPILE=aarch64-linux-gnu- CC=aarch64-linux-gnu-gcc-14 \
  HOSTCC=gcc-14 LOCALVERSION= -j4 Image modules dtbs
```

Run olddefconfig with the same arguments before building. Prepare source,
patches and configuration outside the container. Do not mount host devices,
credentials or the Docker socket. The consumer owns packaging, checksums,
bootloader compatibility, installation and hardware acceptance. Certification
currently checks compiler execution, ARM64 ELF generation and DTB compilation;
a complete consumer kernel build is a separate acceptance gate.
