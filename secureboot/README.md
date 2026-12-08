# Ocelado Linux Secure Boot

Ocelado signs its kernels (OGC and linux-tkg, every build) with its own key.

| File | What it is |
| --- | --- |
| `ocelado-secureboot-ca.crt` / `.der` | **Ocelado Linux Secure Boot CA**. Enroll it as a MOK to boot Ocelado kernels with Secure Boot. Valid 30 years. |
| `ocelado-kernel-signing.crt` | Kernel signing certificate, issued by the CA. Built into the kernels to check module signatures. |

## Enroll the key

On Ocelado: `sudo ocelado-secureboot-enroll`, restart, and on the blue
MokManager screen choose Enroll MOK → Continue → Yes, password `ocelado`.

Anywhere else: `sudo mokutil --import ocelado-secureboot-ca.der`.

## How the kernels are signed

1. OBS builds `kernel-tkg` and `kernel-ogc` **unsigned** (`kernel-<flavor>-unsigned`,
   not published). The kernel trusts `ocelado-kernel-signing.crt` for modules.
2. The workflow `sign-kernels.yml` downloads those builds, signs vmlinuz
   (Authenticode, `sbsign`) and every module (PKCS#7, the format of the
   kernel's `scripts/sign-file`), detached, and commits the signatures to
   `kernel-tkg-signed` / `kernel-ogc-signed` on OBS
   (`scripts/secureboot/sign-obs-kernels.sh`).
3. `kernel-*-signed` attach the signatures to the very same binaries (exact
   build pinned) and ship the real `kernel-<flavor>` packages.

The signing key lives only in the GitHub secret `OCELADO_KERNEL_SIGNING_KEY`.
The CA key is kept offline; it is only needed to issue a new signing
certificate (`scripts/secureboot/make-keys.sh` creates both).
