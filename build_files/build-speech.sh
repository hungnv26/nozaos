#!/usr/bin/bash
# Compiles whisper.cpp, which turns speech into words, and fetches Piper, which
# reads text aloud: what "Talking to the assistant" needs (change plan 8g). Only
# the version of NozaOS for Nvidia cards has them; for the other one the folder
# stays empty. Used by the Containerfile's "speech" stage.
#
#   build-speech.sh BASE_IMAGE FOLDER WHISPER_VERSION SHA256 PIPER_WHEEL_ADDRESS SHA256

set -euo pipefail

base="$1" out="$2" whisper="$3" whisper_sum="$4" piper="$5" piper_sum="$6"
mkdir -p "${out}"
if [[ "${base}" != *nvidia* ]]; then
    echo "The standard version has no speech."
    exit 0
fi
work="$(mktemp -d -p /var/tmp)"
trap 'rm -rf "${work}"' EXIT

fetch() {
    curl --fail --silent --show-error --location --retry 5 --output "$1" "$2"
    echo "$3  $1" | sha256sum --check --strict
}
fetch "${work}/whisper.tar.gz" "https://github.com/ggml-org/whisper.cpp/archive/refs/tags/v${whisper}.tar.gz" "${whisper_sum}"
fetch "${work}/piper.zip" "${piper}" "${piper_sum}"

dnf5 install -y --setopt=install_weak_deps=False \
    cmake gcc-c++ ninja-build vulkan-headers vulkan-loader-devel glslc spirv-headers-devel unzip
mkdir "${work}/src"
tar -xzf "${work}/whisper.tar.gz" -C "${work}/src" --strip-components=1 --no-same-owner
# In one piece, and for any PC of the last ten years rather than for the one
# that compiles it.
cmake -S "${work}/src" -B "${work}/build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_SHARED_LIBS=OFF -DGGML_NATIVE=OFF -DGGML_VULKAN=ON -DGGML_OPENMP=OFF \
    -DWHISPER_BUILD_TESTS=OFF -DWHISPER_BUILD_EXAMPLES=ON -DWHISPER_BUILD_SERVER=ON
cmake --build "${work}/build" --target whisper-server
install -D -s -m 0755 "${work}/build/bin/whisper-server" "${out}/usr/libexec/nozaos-speech/whisper-server"
install -D -m 0644 "${work}/src/LICENSE" "${out}/usr/share/licenses/nozaos-speech/whisper.cpp-LICENSE"

mkdir -p "${out}/usr/lib/nozaos-speech"
# Without the parts for training voices and for Hebrew (22 MB).
unzip -q "${work}/piper.zip" -d "${out}/usr/lib/nozaos-speech" -x 'piper/*' 'piper_tts/hebrew/*' 'piper_tts/train/*' 'piper_tts/img/*' '*.data/*'
find "${out}/usr/lib/nozaos-speech" -ipath '*dist-info*' -iname '*COPYING*' -o -ipath '*dist-info*' -iname '*LICENSE*' |
    while read -r file; do cp "${file}" "${out}/usr/share/licenses/nozaos-speech/piper-$(basename "${file}")"; done
cat > "${out}/usr/share/licenses/nozaos-speech/README" << 'TEXT'
whisper.cpp    MIT              https://github.com/ggml-org/whisper.cpp
Piper          GPL-3.0-or-later https://github.com/OHF-Voice/piper1-gpl (its source is there, under the tag of the version used)

Not part of NozaOS, downloaded when "Talking to the assistant" is set up:
Whisper large-v3-turbo, by OpenAI       MIT
The Vietnamese voice "vais1000"         CC BY 4.0, made from the VAIS-1000 Vietnamese speech synthesis corpus
                                        https://ieee-dataport.org/documents/vais-1000-vietnamese-speech-synthesis-corpus
TEXT
du -sh "${out}"
