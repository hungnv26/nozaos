"""Takes what is personal out of text before it goes into a report.

Everything a report holds passes through Redactor.clean(): the facts about
the PC, the check-up findings, the journal lines and the person's own words.
What is taken out, in this order:

    keys and passwords      private key blocks, "password=…", "Bearer …"
    web addresses           the part after "?" or "#", and "name:password@"
    e-mail addresses        -> [email]
    files of people         /home/<anyone>/… and plugged-in drives: the
                            whole path goes, the extension stays (~/[removed].pdf)
    who and where           Wi-Fi network names -> [network], the PC's name
                            -> [pc], the person's real name -> [name], the
                            account name -> [user]
    addresses of devices    MAC -> [mac], IPv4 and IPv6 -> [ip]
    numbers that identify   UUIDs -> [id], serial numbers, long hex strings
                            and anything that looks like a key -> [removed]

It is the same every time for the same input, and it prefers taking out too
much over too little. Two limits, on purpose:

  * An account or network name that is also an everyday word ("an", "home")
    is only taken out where it clearly is a name: in a path, after "user",
    before "@". Otherwise "an error" would become "[user] error" in every
    line, and the word by itself gives nobody away.
  * A file name with spaces that stands outside quotes is followed as far
    as the next "/" or ".ext"; words after that stay.

The words in square brackets are never translated: tests look for them.
"""

import ipaddress
import re
import unicodedata

USER, NAME, PC, NETWORK = "[user]", "[name]", "[pc]", "[network]"
EMAIL, IP, MAC, ID, GONE = "[email]", "[ip]", "[mac]", "[id]", "[removed]"
FOLDER, DRIVE, KEY = "[folder]", "[drive]", "[key removed]"

# Everyday words, and short Vietnamese names that are also English words.
# A name in this list is only taken out where it clearly is a name.
COMMON_WORDS = frozenset("""
a an the and or not no yes in on at to of for by as is it be do go if so up us we he me my am are was
has had can may will all any new old one two out off get set put run use add end log key id ip pc mac
file files folder name names user users admin administrator root test guest home host local default
system public nobody live linux fedora nozaos kde plasma error warning failed true false none null
removed email network drive wifi internet office work family desktop laptop computer server
man van son sun long hung dung tan tin lan bay ban cam dan hue sang sing than thin tam ten bang bin
chi hang hat hop lam loan mat mi phi sen tai tung vi vu yen ha hi le la ok tu thu sys dev tmp etc var
usr opt lib mnt proc boot day kim hoa mai nam
""".split())

# Names a PC has before anyone named it.
GENERIC_HOSTS = frozenset("nozaos localhost localhost.localdomain fedora linux pc computer desktop laptop".split())

# Connections NetworkManager makes itself; they name no place.
GENERIC_NETWORKS = re.compile(r"(?i)^(lo|wired connection \d+|ethernet connection \d+|virbr\d+|docker\d+|podman\d+|tailscale\d+|tun\d+)$")

# Folders in a home whose names are the same on every PC. Their name stays;
# what is inside them goes like everything else.
KEPT_FOLDERS = frozenset((".config", ".local", ".cache", ".var"))

# Not e-mail addresses, though they have an "@" and a dot: systemd units
# ("user@1000.service") and pictures for sharp screens ("icon@2x.png").
NOT_MAIL_ENDINGS = frozenset("""
service scope socket target timer mount automount slice path device swap png svg jpg jpeg webp conf so desktop
""".split())

ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
PEM = re.compile(r"-----BEGIN [A-Z0-9 ]+-----.*?(?:-----END [A-Z0-9 ]+-----|\Z)", re.S)
URL = re.compile(r"\b([A-Za-z][A-Za-z0-9+.-]{1,15}://)([^\s\"'<>\\^`{|}]+)")
SECRET = re.compile(
    r"(?i)\b([\w.-]*?(?:password|passwd|passphrase|secret|token|api[_-]?key|access[_-]?key|private[_-]?key|psk))"
    r"([\"']?\s*[=:]\s*)(\"[^\"\n]*\"|'[^'\n]*'|[^\s,;&]+)")
# sudo writes the folder it was called from, which may hold spaces, between
# fixed words: "PWD=/var/home/an/My work ; USER=root".
SUDO_FOLDER = re.compile(r"\b(PWD=)[^\n]*?(\s+;\s+USER=)")
AUTHORIZATION = re.compile(r"(?i)\b(authorization\s*[=:]\s*(?:[A-Za-z]+\s+)?)\S+")
BEARER = re.compile(r"\b([Bb]earer\s+)[A-Za-z0-9._~+/=-]{12,}")
KNOWN_KEYS = re.compile(
    r"(?<![A-Za-z0-9])(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|xox[abprs]-[A-Za-z0-9-]{10,}"
    r"|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,})")
MAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
LONG_COLON_HEX = re.compile(r"(?<![\w:])(?:[0-9A-Fa-f]{2}:){7,}[0-9A-Fa-f]{2}(?![\w])(?!:[0-9A-Fa-f])")
MAC_ADDRESS = re.compile(
    r"(?<![\w])(?<![0-9A-Fa-f][:-])[0-9A-Fa-f]{2}([:-])[0-9A-Fa-f]{2}(?:\1[0-9A-Fa-f]{2}){4}(?![\w])(?![:-][0-9A-Fa-f])")
IPV6 = re.compile(r"(?<![\w:.])([0-9A-Fa-f:]{2,30}:\d{1,3}(?:\.\d{1,3}){3}|[0-9A-Fa-f:]{2,39})(%[\w.-]+)?(?![\w])")
IPV4 = re.compile(r"(?<![\w.])(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?![\w])(?!\.\d)")
UUID = re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}(?![0-9A-Fa-f])")
SERIAL = re.compile(
    r"(?i)\b(serial[ _-]?(?:number|num|no\.?)?|s/n|imei)(\s*[=:#]\s*|\s+(?=[A-Za-z._-]*\d))([A-Za-z0-9][A-Za-z0-9._-]{3,})")
LONG_HEX = re.compile(r"(?<![A-Za-z0-9])(?:0x)?[0-9A-Fa-f]{20,}(?![A-Za-z0-9])")
TOKEN = re.compile(r"(?<![A-Za-z0-9+_-])[A-Za-z0-9+_-]{24,}={0,2}(?![A-Za-z0-9+_-])")
# Units that systemd names after a path: run-media-<user>-<drive>.mount.
PATH_UNIT = re.compile(r"\b((?:run-media|var-home|home|media|mnt)-)[^\s/]+?(\.(?:mount|automount|swap|device))\b")

EXTENSION = re.compile(r"(?<=[^.\s/\\])\.[A-Za-z][A-Za-z0-9]{0,7}$")
PATH_STOP = "\"'<>|;,()=:\t"
NOT_IN_NAME = r"[^/\\\s\"'<>|:;,()=]+"


def nfc(text):
    return unicodedata.normalize("NFC", text)


def without_marks(text):
    """"Ngô Văn Đức" as "Ngo Van Duc"."""
    bare = "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")
    return nfc(bare.replace("đ", "d").replace("Đ", "D"))


def is_common(word):
    return word.casefold() in COMMON_WORDS


def between_letters(needle, flags=0):
    """A pattern for `needle` where no letter touches it on either side.
    Digits, "_" and "-" may: "an_backup" holds the name "an"."""
    return re.compile(r"(?<![^\W\d_])" + re.escape(needle) + r"(?![^\W\d_])", flags)


def anywhere(needle, flags=0):
    return re.compile(re.escape(needle), flags)


def looks_random(token):
    """Whether a long run of letters and digits is a key rather than a name.

    Names are made of words ("NetworkManagerSettingsConnection12",
    "xdg-desktop-portal-kde-6"); keys are not."""
    token = token.rstrip("=")
    letters = sum(1 for c in token if c.isalpha())
    digits = sum(1 for c in token if c.isdigit())
    if not letters:
        return digits >= 24
    if not digits and (token.islower() or token.isupper()):
        return False
    if len(re.findall(r"\d+", token)) >= 4:
        return True
    in_words = sum(len(piece) for piece in re.findall(r"[A-Z]?[a-z]+|[A-Z]+", token) if len(piece) >= 4)
    return in_words / letters < 0.5


class Identity:
    """Who and where this PC is: what has to be taken out by name."""

    def __init__(self, user="", real_name="", homes=(), host="", networks=()):
        self.user = nfc(user or "").strip()
        self.real_name = nfc(real_name or "").strip()
        self.homes = tuple(sorted({nfc(home).rstrip("/") for home in homes if home and len(home.rstrip("/")) >= 4},
                                  key=lambda home: (-len(home), home)))
        self.host = nfc(host or "").strip()
        self.networks = tuple(sorted({nfc(name).strip() for name in networks if name and name.strip()},
                                     key=lambda name: (-len(name), name)))


class Redactor:
    def __init__(self, identity=None):
        self.identity = identity or Identity()
        self._prefix = self._path_prefixes()
        self._names = self._name_rules()

    # -- building the rules ---------------------------------------------------
    def _path_prefixes(self):
        homes = "|".join(re.escape(home) + r"(?![\w.-])" for home in self.identity.homes)
        home = (homes + "|" if homes else "") + r"(?:/var)?/home/" + NOT_IN_NAME + r"|(?<![\w/.~-])~(?=[/\\])"
        media = r"(?:/run)?/media/" + NOT_IN_NAME
        # What a Windows program calls the same folders.
        wine = r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]+(?:[Uu]sers|(?:var[\\/]+)?home)[\\/]+" + NOT_IN_NAME
        return re.compile(f"(?P<wine>{wine})|(?P<home>{home})|(?P<media>{media})")

    def _name_rules(self):
        """[(pattern, replacement)] for the names of this PC and its owner.

        The order matters when one word is two things at once (a network
        called like the account): the places that say what a name is come
        first, the name wherever it stands comes last.
        """
        who = self.identity
        said, quoted, bare = [], [], []

        if who.user:
            user = re.escape(who.user)
            said += [
                (re.compile(r"(?i)\b((?:user(?:name)?|acct|account|login|logname|owner)(?:\s*[=:]\s*|\s+)[\"']?)"
                            + user + r"(?![\w-])"), r"\1" + USER),
                (re.compile(r"(\d\()" + user + r"(\))"), r"\1" + USER + r"\2"),
                (re.compile(r"(?<![\w.-])" + user + r"(?=\(uid=)"), USER),
                (re.compile(r"(?<![\w.@-])" + user + r"(@)(?=[\w\[])"), USER + r"\1"),
                (re.compile(r"(~)" + user + r"(?![\w-])"), r"\1" + USER),
                (re.compile(r"\b(for\s+)" + user + r"(?=\s+from\b)"), r"\1" + USER),
                (re.compile(r"(sudo(?:\[\d+\])?:\s+)" + user + r"(\s+:)"), r"\1" + USER + r"\2"),
                (re.compile(r"(?<=/)" + user + r"(?![\w.-])"), USER),
            ]

        for network in who.networks:
            if GENERIC_NETWORKS.match(network):
                continue
            escaped = re.escape(network)
            said.append((re.compile(
                r"(?i)\b((?:ssid|network|connection|connected to|wi-?fi)(?:\s*[=:]\s*|\s+)[\"']?)" + escaped + r"(?![\w-])"),
                r"\1" + NETWORK))
            quoted.append((re.compile(r"([\"'])" + escaped + r"\1"), r"\1" + NETWORK + r"\1"))
            if len(network) >= 3 and not is_common(network):
                bare.append((between_letters(network), NETWORK))

        if who.user:
            quoted.append((re.compile(r"([\"'])" + re.escape(who.user) + r"\1"), r"\1" + USER + r"\1"))

        if who.host:
            for spelled in dict.fromkeys((who.host, who.host.split(".")[0])):
                if len(spelled) >= 3 and spelled.casefold() not in GENERIC_HOSTS and not is_common(spelled):
                    bare.append(((anywhere if len(spelled) >= 6 else between_letters)(spelled, re.I), PC))

        if who.user and len(who.user) >= 3 and not is_common(who.user):
            bare.append(((anywhere if len(who.user) >= 6 else between_letters)(who.user, re.I), USER))

        if who.real_name:
            for spelled in dict.fromkeys((who.real_name, without_marks(who.real_name))):
                pieces = spelled.split()
                if len(pieces) >= 2:
                    joined = r"[\s._-]{0,3}".join(re.escape(piece) for piece in pieces)
                    bare.append((re.compile(r"(?<![^\W\d_])" + joined + r"(?![^\W\d_])", re.I), NAME))
            # Each part of the name by itself, written the way the person
            # writes it ("Ngô", "Brian"), not in every spelling.
            for part in who.real_name.split():
                for spelled in dict.fromkeys((part, without_marks(part))):
                    marked = spelled != without_marks(spelled)
                    if (marked or len(spelled) >= 3) and not is_common(spelled):
                        bare.append((between_letters(spelled), NAME))
        return said + quoted + bare

    # -- the steps --------------------------------------------------------------
    @staticmethod
    def _url(match):
        scheme, rest = match.groups()
        cut = min((rest.find(mark) for mark in "?#" if mark in rest), default=-1)
        head, mark = (rest[:cut], rest[cut]) if cut >= 0 else (rest, "")
        authority, slash, path = head.partition("/")
        if "@" in authority:
            authority = GONE + "@" + authority.rsplit("@", 1)[1]
        return scheme + authority + slash + path + (mark + GONE if mark else "")

    @staticmethod
    def _mail(match):
        ending = match.group(1).rsplit(".", 1)[1].casefold()
        if ending in NOT_MAIL_ENDINGS or not ending.isalpha():
            return match.group(0)
        return EMAIL

    @staticmethod
    def _ipv6(match):
        candidate, zone = match.group(1), match.group(2) or ""
        if candidate.count(":") < 2 or not re.search(r"[0-9A-Fa-f]", candidate):
            return match.group(0)
        for stripped, rest in ((candidate, ""), (candidate.rstrip(":"), candidate[len(candidate.rstrip(":")):])):
            try:
                address = ipaddress.IPv6Address(stripped)
            except ValueError:
                continue
            if address.is_loopback:
                return match.group(0)
            return IP + rest
        return match.group(0) if not zone else match.group(0)

    @staticmethod
    def _ipv4(match):
        numbers = [int(part) for part in match.groups()]
        if any(number > 255 for number in numbers):
            return match.group(0)
        if numbers[0] == 127 or numbers == [0, 0, 0, 0]:
            return match.group(0)  # this PC itself: says nothing about where it is
        return IP

    @staticmethod
    def _token(match):
        return GONE if looks_random(match.group(0)) else match.group(0)

    @staticmethod
    def _kept(tail):
        """What stays of the part of a path below a home folder."""
        parts = [part for part in re.split(r"[\\/]+", tail) if part]
        if not parts:
            return "/" if tail else ""
        kept = ""
        if parts[0] in KEPT_FOLDERS:
            kept, parts = "/" + parts[0], parts[1:]
            if not parts:
                return kept
        extension = EXTENSION.search(parts[-1])
        return kept + "/" + GONE + (extension.group(0) if extension else "")

    @staticmethod
    def _run_end(line, start):
        """Where the run of path characters that begins at `start` ends."""
        position = start
        while position < len(line):
            character = line[position]
            if character == "\\" and position + 1 < len(line) and line[position + 1] == " ":
                position += 2  # a space written as "\ "
                continue
            if character.isspace() or character in PATH_STOP:
                break
            position += 1
        return position

    def _tail_end(self, line, start, quote):
        """Where a path under a home folder ends. `start` is just after the
        home folder; `quote` is the quote mark the path began after, if any."""
        if quote:
            closing = line.find(quote, start)
            return closing if closing >= 0 else len(line)
        end = self._run_end(line, start)
        # A name with spaces: follow it while a later word still belongs to
        # a path, which shows by a "/" in it or an extension at its end.
        position, looked = end, 0
        while looked < 8 and position + 1 < len(line) and line[position] == " " and not line[position + 1].isspace():
            word_end = self._run_end(line, position + 1)
            word = line[position + 1:word_end]
            if not word or word[0] in "/~-[" or re.match(r"[A-Za-z]:[\\/]", word):
                break
            looked += 1
            if "/" in word or "\\" in word or EXTENSION.search(word):
                end = word_end
            position = word_end
        return end

    def _paths_in_line(self, line):
        out, position = [], 0
        while True:
            match = self._prefix.search(line, position)
            if match is None:
                break
            start, end = match.start(), match.end()
            # The words this path is the end of: "/sysroot/…/var/home/an" is
            # still that home; "https://example.org/home/news" is no file.
            run_start = start
            while run_start > position and not line[run_start - 1].isspace() and line[run_start - 1] not in "\"'<>|;,()=":
                run_start -= 1
            before = line[run_start:start]
            if "://" in before and not before.casefold().startswith("file://"):
                out.append(line[position:end])
                position = end
                continue
            if before and before[-1].isalnum() and before.startswith("/"):
                start = run_start
            out.append(line[position:start])
            stands_for = DRIVE if match.group("media") else "~"
            if end < len(line) and line[end] in "/\\":
                quote = line[start - 1] if start and line[start - 1] in "\"'" else ""
                tail_end = self._tail_end(line, end, quote)
                out.append(stands_for + self._kept(line[end:tail_end]))
                position = tail_end
            else:
                out.append(stands_for)
                position = end
        out.append(line[position:])
        return "".join(out)

    def clean(self, text, hide=()):
        """`text` with what is personal taken out.

        hide: [(exact words, what to put instead)] for this text only, for
        names the caller knows are in it (a folder a check-up named).
        """
        if not text:
            return ""
        text = nfc(str(text)).replace("\r\n", "\n").replace("\r", "\n")
        text = CONTROL.sub("", ANSI.sub("", text))

        text = PEM.sub(KEY, text)
        text = URL.sub(self._url, text)
        text = AUTHORIZATION.sub(r"\1" + GONE, text)
        text = BEARER.sub(r"\1" + GONE, text)
        text = SUDO_FOLDER.sub(r"\1" + GONE + r"\2", text)
        text = SECRET.sub(r"\1\2" + GONE, text)
        text = KNOWN_KEYS.sub(GONE, text)
        text = MAIL.sub(self._mail, text)

        text = "\n".join(self._paths_in_line(line) for line in text.split("\n"))
        text = PATH_UNIT.sub(r"\1" + GONE + r"\2", text)

        for words, instead in sorted(hide, key=lambda pair: (-len(pair[0]), pair[0])):
            words = nfc(words).strip()
            if words:
                text = between_letters(words).sub(instead, text)
        for pattern, instead in self._names:
            text = pattern.sub(instead, text)

        text = LONG_COLON_HEX.sub(GONE, text)
        text = MAC_ADDRESS.sub(MAC, text)
        text = IPV6.sub(self._ipv6, text)
        text = IPV4.sub(self._ipv4, text)
        text = UUID.sub(ID, text)
        text = SERIAL.sub(r"\1\2" + GONE, text)
        text = LONG_HEX.sub(GONE, text)
        text = TOKEN.sub(self._token, text)
        return text

    def left_over(self, text):
        """The names of this PC and its owner that are still in `text` as
        whole words, for a last look before a report is shown. Everyday
        words are not counted."""
        who, found = self.identity, []
        candidates = [who.user, who.real_name, who.host] + list(who.networks) + list(who.homes)
        for candidate in candidates:
            if not candidate or len(candidate) < 3 or is_common(candidate):
                continue
            if candidate.casefold() in GENERIC_HOSTS or GENERIC_NETWORKS.match(candidate):
                continue
            if between_letters(candidate, re.I).search(text):
                found.append(candidate)
        return found
