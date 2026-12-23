#!/usr/bin/env bash
# Static checks for everything in this repo: scripts, config files, QML, SVG
# and the generated artwork, and the unit tests of the AI core. Nothing is
# built and nothing is changed.
#
#     tools/lint.sh
#
# Needs shellcheck, python3, yamllint, desktop-file-validate and qmllint. The
# "Lint" workflow runs it in a Fedora container that has them; a check whose
# tool is missing is reported as a failure, not passed over.

set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

failed=0
step() { printf '\n== %s\n' "$1"; }
bad() {
    printf 'FAIL: %s\n' "$1"
    failed=1
}
need() {
    if ! command -v "$1" > /dev/null 2>&1; then
        bad "$1 is not installed"
        return 1
    fi
}

step "Shell scripts (shellcheck)"
if need shellcheck; then
    # Every file that starts with a shell "#!" line, plus the *.sh files that
    # are only ever sourced. -x lets shellcheck follow those "source" lines.
    mapfile -t scripts < <({
        grep -rlE '^#!.*\b(ba)?sh\b' build_files .github/scripts tools \
            system_files/usr/bin system_files/usr/libexec 2> /dev/null
        find build_files .github/scripts tools -name '*.sh'
    } | sort -u)
    echo "${#scripts[@]} scripts"
    shellcheck -x "${scripts[@]}" || bad "shellcheck found problems"
fi

step "Python"
export PYTHONPYCACHEPREFIX="${TMPDIR:-/tmp}/nozaos-lint-pycache"
# Every .py file, and the programs under usr/bin and usr/libexec that are
# Python without saying so in their name.
while IFS= read -r file; do
    python3 -m py_compile "${file}" || bad "${file} does not compile"
done < <(
    find tools build_files .github/scripts tests system_files/usr/lib server webapp -name '*.py' 2> /dev/null | sort
    grep -l -E '^#!.*python' system_files/usr/bin/* system_files/usr/libexec/* 2> /dev/null | sort
)

step "AI core (unit tests)"
# Plain unittest, no extra packages. The tests talk to a stand-in model on
# 127.0.0.1 (tests/ai/standin.py) and keep to temporary folders, so they need
# no network, no key and no desktop. PYTHONPYCACHEPREFIX, set above, keeps
# Python from leaving __pycache__ folders in system_files/.
PYTHONPATH=system_files/usr/lib/nozaos-ai python3 -m unittest discover -s tests/ai -v ||
    bad "the AI core's unit tests failed"

step "NozaOS's other programs (unit tests)"
# One folder under tests/ for each: the channel tool, the Security page's
# status script, the file import, the problem report, the cloud drives. Each
# is plain unittest and needs no network and no desktop. The programs' own
# folders under system_files/usr/lib are on the path, as on an installed
# system.
program_path="$(find system_files/usr/lib -maxdepth 1 -name 'nozaos-*' -type d | sort | paste -sd: -)"
for folder in tests/*/; do
    area="$(basename "${folder}")"
    [[ "${area}" == ai || "${area}" == translations ]] && continue
    ls "${folder}"test_*.py > /dev/null 2>&1 || continue
    PYTHONPATH="${program_path}" python3 -m unittest discover -s "${folder}" ||
        bad "the unit tests in tests/${area} failed"
done

step "Translations"
# The tools first (plain unittest), then the translations themselves: every
# .po file reads cleanly, every text has a translation with its placeholders
# and tags intact, and NozaOS's own programs, launchers and Settings pages
# have no text left in English only.
python3 -m unittest discover -s tests/translations ||
    bad "the translation tools' tests failed"
python3 tools/translations.py check | tail -n 40
[[ "${PIPESTATUS[0]}" -eq 0 ]] || bad "a translation is missing or damaged; see above"

step "JSON, TOML, XML and SVG are well formed"
python3 - << 'PY' || bad "a data file does not parse"
import json, pathlib, sys, tomllib
import xml.etree.ElementTree as ET

bad = 0
count = 0
for path in sorted(pathlib.Path(".").rglob("*")):
    # output/ holds test results and screenshots; it is not part of the repo.
    if ".git" in path.parts or path.parts[0].startswith("_build") or path.parts[0] == "output" or not path.is_file() or path.is_symlink():
        continue
    try:
        if path.suffix == ".json":
            json.loads(path.read_text())
        elif path.suffix == ".toml":
            tomllib.loads(path.read_text())
        elif path.suffix in (".svg", ".xml", ".xbel"):
            ET.parse(path)
        else:
            continue
        count += 1
    except Exception as error:
        print(f"{path}: {error}")
        bad += 1
print(f"{count} files")
sys.exit(1 if bad else 0)
PY

step "YAML (yamllint)"
if need yamllint; then
    yamllint -d '{extends: relaxed, rules: {line-length: disable}}' \
        .github system_files/etc/containers/registries.d || bad "yamllint found problems"
fi

step "App menu entries (desktop-file-validate)"
if need desktop-file-validate; then
    for file in system_files/usr/share/applications/*.desktop system_files/etc/skel/Desktop/*.desktop; do
        # Desktop links use keys only KDE knows; the validator rejects those.
        grep -q '^Type=Link' "${file}" && continue
        desktop-file-validate "${file}" || bad "${file}"
    done
fi

step "QML (qmllint)"
qmllint="$(command -v qmllint-qt6 || command -v qmllint || echo /usr/lib64/qt6/bin/qmllint)"
if [[ -x "${qmllint}" ]]; then
    mapfile -t qml < <(find system_files settings_pages -name '*.qml' | sort)
    echo "${#qml[@]} files"
    # Warnings are printed for the reader; only errors fail the check. The
    # "unqualified" warnings are about i18n(), which Plasma provides at run time.
    "${qmllint}" -I /usr/lib64/qt6/qml --unqualified disable "${qml[@]}" || bad "qmllint found errors"
else
    bad "qmllint is not installed"
fi

step "Generated artwork matches its generators"
work="$(mktemp -d)"
cp -a system_files tools translations "${work}/"
(
    cd "${work}" || exit 1
    for generator in tools/make-*.py; do
        python3 "${generator}" > /dev/null || exit 1
    done
) || bad "a generator failed"
if ! diff -r --no-dereference system_files "${work}/system_files" > "${work}/diff.txt"; then
    head -n 20 "${work}/diff.txt"
    bad "files under system_files/ differ from what the tools/make-*.py scripts write; run them and commit"
fi
if ! diff -r translations "${work}/translations" > "${work}/diff.txt"; then
    head -n 20 "${work}/diff.txt"
    bad "files under translations/ differ from what tools/make-app-names.py writes; run it and commit"
fi
rm -rf "${work}"

step "Links point at files that exist"
broken="$(find system_files -type l ! -exec test -e {} \; -print)"
if [[ -n "${broken}" ]]; then
    echo "${broken}"
    bad "broken links"
fi

step "Signing key"
cmp cosign.pub system_files/etc/pki/containers/nozaos.pub || bad "the image's copy of the public key differs from cosign.pub"
if [[ -d .git ]] && command -v git > /dev/null 2>&1; then
    if git ls-files --error-unmatch cosign.key > /dev/null 2>&1; then
        bad "the private key cosign.key is tracked by git"
    fi
fi

echo
if [[ "${failed}" -ne 0 ]]; then
    echo "Lint failed."
    exit 1
fi
echo "Lint passed."
