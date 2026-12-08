#!/bin/sh
# Create the Ocelado Linux Secure Boot keys. Run ONCE, on your own computer.
#
#   sh make-keys.sh [directory]      (default: ./ocelado-secureboot-keys)
#
# Creates:
#   ca.key        Ocelado Linux Secure Boot CA, private key. Keep it OFFLINE
#                 (USB stick, password manager). Only needed to issue a new
#                 signing certificate (every few years or if one leaks).
#   ca.crt/.der   CA certificate (public, 30 years). The one users enroll
#                 with mokutil and the one sent to Epic (EAC Linux v2).
#   signing.key   kernel signing key, private. Goes ONLY into the GitHub
#                 secret OCELADO_KERNEL_SIGNING_KEY; delete the local copy.
#   signing.crt   signing certificate (public, 10 years), issued by the CA.
#                 Goes into the repository (kernels trust it for modules).
set -eu
umask 077
dir="${1:-ocelado-secureboot-keys}"
[ -e "$dir/ca.key" ] && { echo "$dir/ca.key already exists, not overwriting" >&2; exit 1; }
mkdir -p "$dir"
cd "$dir"

cat > ca.cnf <<'CNF'
[req]
distinguished_name = dn
prompt = no
x509_extensions = ext
[dn]
O = Ocelado Linux
CN = Ocelado Linux Secure Boot CA
[ext]
basicConstraints = critical, CA:TRUE
keyUsage = critical, keyCertSign, cRLSign
subjectKeyIdentifier = hash
CNF

cat > signing.cnf <<'CNF'
[req]
distinguished_name = dn
prompt = no
[dn]
O = Ocelado Linux
CN = Ocelado Linux Kernel Signing Key 1
[ext]
basicConstraints = critical, CA:FALSE
keyUsage = critical, digitalSignature
extendedKeyUsage = codeSigning
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid
CNF

openssl req -new -x509 -newkey rsa:4096 -sha256 -nodes -days 10950 \
    -config ca.cnf -keyout ca.key -out ca.crt
openssl x509 -in ca.crt -outform DER -out ca.der

openssl req -new -newkey rsa:2048 -sha256 -nodes \
    -config signing.cnf -keyout signing.key -out signing.csr
openssl x509 -req -in signing.csr -sha256 -days 3650 \
    -CA ca.crt -CAkey ca.key -set_serial "0x$(openssl rand -hex 16)" \
    -extfile signing.cnf -extensions ext -out signing.crt
rm -f signing.csr ca.cnf signing.cnf
chmod 644 ca.crt ca.der signing.crt

openssl verify -CAfile ca.crt signing.crt
echo
echo "CA:      $(openssl x509 -in ca.crt -noout -subject)"
echo "         $(openssl x509 -in ca.crt -noout -fingerprint -sha256)"
echo "Signing: $(openssl x509 -in signing.crt -noout -subject)"
echo "         $(openssl x509 -in signing.crt -noout -fingerprint -sha256)"
cat <<MSG

Next:
 1. Put signing.key in the GitHub secret OCELADO_KERNEL_SIGNING_KEY
    (ocelado-linux/ocelado-packages -> Settings -> Secrets and variables ->
    Actions -> New repository secret), pasting the whole file, then:
        shred -u $dir/signing.key
 2. Send ca.crt and signing.crt (public) to be added to the repository.
 3. Move ca.key somewhere offline and remove it from this computer.
MSG
