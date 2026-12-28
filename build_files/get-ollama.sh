#!/usr/bin/bash
# Fetches Ollama's own release, checks it, and puts the parts NozaOS ships
# under the folder given. Used by the Containerfile's "ollama" stage.
#
#   get-ollama.sh VERSION SHA256 FOLDER

set -euo pipefail

version="$1" sum="$2" out="$3"
work="$(mktemp -d -p /var/tmp)"
trap 'rm -rf "${work}"' EXIT

curl --fail --silent --show-error --location --retry 5 --output "${work}/ollama.tar.zst" \
    "https://github.com/ollama/ollama/releases/download/v${version}/ollama-linux-amd64.tar.zst"
echo "${sum}  ${work}/ollama.tar.zst" | sha256sum --check --strict

mkdir -p "${out}/usr"
# cuda_*: for Nvidia's cards only, 2.5 GB. Vulkan does the same work.
tar --zstd -xf "${work}/ollama.tar.zst" -C "${out}/usr" --no-same-owner --exclude='lib/ollama/cuda_*' --exclude='*llama-quantize*'

# The licences go where the others are.
mkdir -p "${out}/usr/share/licenses/ollama"
# Its own is not in the release.
curl --fail --silent --show-error --location --retry 5 --output "${out}/usr/share/licenses/ollama/LICENSE" \
    "https://raw.githubusercontent.com/ollama/ollama/v${version}/LICENSE"
find "${out}/usr/lib/ollama" -maxdepth 1 \( -name '*LICENSE*' -o -name '*NOTICE*' \) \
    -exec mv -t "${out}/usr/share/licenses/ollama" {} +

[[ -x "${out}/usr/bin/ollama" && -e "${out}/usr/lib/ollama/vulkan/libggml-vulkan.so" ]] || {
    echo "Ollama's release does not hold what is expected of it:" >&2
    find "${out}" | head -50 >&2
    exit 1
}
du -sh "${out}"
