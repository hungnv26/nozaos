#!/bin/bash
# Keeps what the base image's makers changed in packaged files when the
# build upgrades those packages.
#
#   keep-base-changes.sh record  <folder>    before any package work
#   keep-base-changes.sh restore <folder>    after the last of it
#
# The base image is Fedora's packages plus changes its makers made to files
# those packages own: Universal Blue rewrites the service that sets up the
# app sources, the image builder (rpm-ostree) adds path rules to the security
# policy and leaves /var empty, and so on. An upgraded package brings its own
# copy of each file back. On 2026-12-23 the Nvidia version, whose base lags
# Fedora's updates, got all of these at once: home folders with a label no
# rule knew (no wallet at the first sign-in) and Fedora's own app source
# switched on (the app preinstall failed).
#
# "record" notes every packaged text file whose content differs from its
# package's, with a copy, and every packaged path that is absent. "restore"
# puts the copies back where a package replaced them, and removes the absent
# paths that came back. Configuration files are left alone: rpm itself keeps
# a changed one. So are files that are made on the system (rpm's "ghost"
# files), and anything that is not text, which is a cache or a program and
# has to match the upgraded package.

set -euo pipefail

MODE="$1"
KEEP="$2"

# One line per packaged file that is not as its package has it: either
# "missing" or nine marks (the third is 5 when the content differs), then
# an optional letter for the kind of file, then the path.
differences() {
    LC_ALL=C rpm -Va --noconfig --noghost --nomtime --nouser --nogroup --nomode --nordev --nocaps \
        --nolinkto --nodeps --noscripts 2> /dev/null || true
}

case "${MODE}" in
    record)
        rm -rf "${KEEP}"
        mkdir -p "${KEEP}/files"
        : > "${KEEP}/changed.list"
        : > "${KEEP}/absent.list"
        while IFS= read -r line; do
            [[ "${line}" =~ ^(missing|.{9})\ +([a-z]\ )?(/.*)$ ]] || continue
            marks="${BASH_REMATCH[1]}"
            kind="${BASH_REMATCH[2]}"
            path="${BASH_REMATCH[3]}"
            # Documentation and licences count as ordinary files here.
            [[ "${kind}" != "c " && "${kind}" != "g " ]] || continue
            if [[ "${marks}" == "missing" ]]; then
                echo "${path}" >> "${KEEP}/absent.list"
            elif [[ "${marks:2:1}" == "5" && -f "${path}" && ! -L "${path}" ]]; then
                # Text only, and nothing large: see the top of this file.
                [[ "$(stat -c %s "${path}")" -lt 1048576 ]] || continue
                grep -Iq . "${path}" || continue
                mkdir -p "${KEEP}/files$(dirname "${path}")"
                cp -a "${path}" "${KEEP}/files${path}"
                echo "${path}" >> "${KEEP}/changed.list"
            fi
        done < <(differences)
        echo "Changes of the base image's makers on record: $(wc -l < "${KEEP}/changed.list") changed text files," \
            "$(wc -l < "${KEEP}/absent.list") absent paths."
        ;;
    restore)
        restored=0
        while IFS= read -r path; do
            # A file its new package no longer has stays away.
            [[ -f "${path}" && ! -L "${path}" ]] || continue
            cmp -s "${KEEP}/files${path}" "${path}" && continue
            cat "${KEEP}/files${path}" > "${path}"
            echo "kept the base image's version of ${path}"
            restored=$((restored + 1))
        done < "${KEEP}/changed.list"
        removed=0
        # Longest paths first, so that a folder is empty by its turn.
        while IFS= read -r path; do
            if [[ -L "${path}" || -f "${path}" ]]; then
                rm -f "${path}"
            elif [[ -d "${path}" ]]; then
                # A folder that now holds something the base did not have stays.
                rmdir "${path}" 2> /dev/null || continue
            else
                continue
            fi
            removed=$((removed + 1))
            ((removed > 40)) || echo "removed again, as in the base image: ${path}"
        done < <(sort -r "${KEEP}/absent.list")
        echo "After the package work: ${restored} files put back as the base image had them," \
            "${removed} paths removed again."
        rm -rf "${KEEP}"
        ;;
    *)
        echo "usage: $0 record|restore <folder>" >&2
        exit 2
        ;;
esac
