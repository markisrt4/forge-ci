# Native validation images

The generic Containerfile provides a native toolchain without consumer-specific
libraries. Extend the published image in a consumer-owned Containerfile and
publish it through a trusted workflow. The native-image workflow publishes only
from the default branch, records the immutable GHCR digest, and smoke-tests tools.

Trusted engine registry example (replace the fictional digest with a certified one):

```toml
[repositories.example.native_execution]
runtime = "docker"
image = "ghcr.io/example/native@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
```

Use podman for rootless deployments. Omit the table for host validation.
Consumer configuration cannot select an image or runtime. Hosted validation
mounts the exact engine checkout and consumer source read-only, with a separate
writable build mount. Image pulls occur before network-disabled execution.
The current hosted workflow aggregates native and Python exit codes; mixed
applications with custom provisioning still require their existing Python setup
integration. Private image pulls require separately configured read-only access.
Do not enable production container policy until runtime and image certification
are complete. The full renderer requires a separate application image.
