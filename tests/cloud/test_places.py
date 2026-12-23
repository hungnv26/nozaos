"""Tests for nozaos_cloud.places: the entry in the sidebar of Files."""

import os
import xml.etree.ElementTree as ET

import support
from nozaos_cloud import places

BOOKMARK = "{http://www.freedesktop.org/standards/desktop-bookmarks}icon"

# A sidebar file as Files writes it once it has been used.
USED = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE xbel>
<xbel xmlns:bookmark="http://www.freedesktop.org/standards/desktop-bookmarks" xmlns:kdepriv="http://www.kde.org/kdepriv" xmlns:mime="http://www.freedesktop.org/standards/shared-mime-info">
 <info>
  <metadata owner="http://www.kde.org">
   <kde_places_version>4</kde_places_version>
  </metadata>
 </info>
 <bookmark href="file:///home/an">
  <title>Home</title>
  <info>
   <metadata owner="http://freedesktop.org">
    <bookmark:icon name="user-home"/>
   </metadata>
   <metadata owner="http://www.kde.org">
    <ID>1766473200/0</ID>
    <isSystemItem>true</isSystemItem>
   </metadata>
  </info>
 </bookmark>
 <bookmark href="file:///home/an/Work%20%26%20Play">
  <title>Work &amp; Play</title>
  <info>
   <metadata owner="http://freedesktop.org">
    <bookmark:icon name="folder"/>
   </metadata>
   <metadata owner="http://www.kde.org">
    <ID>1766473200/7</ID>
   </metadata>
  </info>
 </bookmark>
 <separator>
  <info>
   <metadata owner="http://www.kde.org">
    <UDI>/org/kde/fstab/overlay/</UDI>
    <isSystemItem>true</isSystemItem>
    <IsHidden>true</IsHidden>
   </metadata>
  </info>
 </separator>
</xbel>
"""


def entries(text):
    """[(address, title, icon, id)] of a sidebar file."""
    found = []
    for entry in ET.fromstring(text.encode("utf-8")).iter("bookmark"):
        icon = entry.find(f".//{BOOKMARK}")
        found.append((entry.get("href"), entry.findtext("title"), icon.get("name") if icon is not None else None,
                      entry.findtext(".//ID")))
    return found


class Adding(support.CloudTestCase):
    def test_the_entry_goes_in_and_nothing_else_changes(self):
        path = self.with_places(USED)
        self.assertTrue(places.add("onedrive", "OneDrive", "file:///home/an/OneDrive"))
        after = path.read_text(encoding="utf-8")
        self.assertEqual(entries(after)[-1], ("file:///home/an/OneDrive", "OneDrive", "folder-cloud", "nozaos-cloud/onedrive"))
        self.assertEqual(entries(after)[:-1], entries(USED))
        # Every line of the old file is still there, in order, untouched:
        # the new text is the old text with one block put in before </xbel>.
        start = after.index(' <bookmark href="file:///home/an/OneDrive">')
        end = after.index("</bookmark>\n", start) + len("</bookmark>\n")
        self.assertEqual(after[:start] + after[end:], USED)
        self.assertEqual(after[end:], "</xbel>\n")

    def test_the_first_line_stays_exactly_as_it_was(self):
        for first in ('<?xml version="1.0" encoding="UTF-8"?>', "<?xml version='1.0'  encoding='UTF-8' ?>"):
            with self.subTest(first=first):
                path = self.with_places(first + "\n" + USED.split("\n", 1)[1])
                self.assertTrue(places.add("dropbox", "Dropbox", "file:///home/an/Dropbox"))
                after = path.read_text(encoding="utf-8")
                self.assertEqual(after.split("\n")[0], first)
                self.assertEqual(after.count("<?xml"), 1)

    def test_a_file_that_begins_with_a_comment_gets_no_xml_line(self):
        # The file new accounts got until 2026-12-23 began like this. Adding
        # an <?xml line after the comment is the fault that broke it.
        text = "<!-- The sidebar of Files for new accounts. -->\n" + USED.split("\n", 1)[1]
        path = self.with_places(text)
        self.assertTrue(places.add("onedrive", "OneDrive", "file:///home/an/OneDrive"))
        after = path.read_text(encoding="utf-8")
        self.assertEqual(after.split("\n")[0], "<!-- The sidebar of Files for new accounts. -->")
        self.assertNotIn("<?xml", after)
        self.assertIn("nozaos-cloud/onedrive", after)
        self.assertTrue(places.sound(after))

    def test_the_file_new_accounts_get(self):
        path = self.with_places()
        before = path.read_text(encoding="utf-8")
        self.assertTrue(places.add("onedrive", "OneDrive", "file:///home/an/OneDrive"))
        after = path.read_text(encoding="utf-8")
        self.assertEqual(after.split("\n")[:3], before.split("\n")[:3])
        self.assertEqual([entry[0] for entry in entries(after)], ["file:///home/an/OneDrive"])
        self.assertIn("<UDI>/org/kde/fstab/overlay/</UDI>", after)

    def test_an_entry_that_is_there_already_is_not_added_twice(self):
        path = self.with_places(USED)
        self.assertTrue(places.add("onedrive", "OneDrive", "file:///home/an/OneDrive"))
        once = path.read_bytes()
        self.assertTrue(places.add("onedrive", "OneDrive", "file:///home/an/OneDrive"))
        self.assertEqual(path.read_bytes(), once)
        self.assertTrue(places.has("onedrive"))

    def test_an_entry_the_person_made_for_the_same_folder_is_enough(self):
        path = self.with_places(USED)
        self.assertTrue(places.add("work", "Work", "file:///home/an/Work%20%26%20Play"))
        self.assertEqual(path.read_text(encoding="utf-8"), USED)
        self.assertFalse(places.has("work"))

    def test_a_second_drive_gets_an_entry_of_its_own(self):
        path = self.with_places(USED)
        places.add("onedrive", "OneDrive", "file:///home/an/OneDrive")
        places.add("onedrive-2", "OneDrive 2", "file:///home/an/OneDrive%202")
        self.assertEqual([entry[3] for entry in entries(path.read_text(encoding="utf-8"))][-2:],
                         ["nozaos-cloud/onedrive", "nozaos-cloud/onedrive-2"])

    def test_an_address_that_is_not_a_folder(self):
        path = self.with_places(USED)
        self.assertTrue(places.add("google", "Google Drive", "gdrive:/"))
        self.assertEqual(entries(path.read_text(encoding="utf-8"))[-1],
                         ("gdrive:/", "Google Drive", "folder-cloud", "nozaos-cloud/google"))

    def test_a_title_with_signs_xml_keeps_for_itself(self):
        path = self.with_places(USED)
        self.assertTrue(places.add("odd", 'A & B <"c">', "file:///home/an/A%20%26%20B"))
        self.assertEqual(entries(path.read_text(encoding="utf-8"))[-1][1], 'A & B <"c">')

    def test_a_file_whose_first_tag_does_not_name_the_icon_prefix(self):
        path = self.with_places('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xbel>\n<xbel>\n</xbel>\n')
        self.assertTrue(places.add("onedrive", "OneDrive", "file:///home/an/OneDrive"))
        after = path.read_text(encoding="utf-8")
        self.assertEqual(entries(after), [("file:///home/an/OneDrive", "OneDrive", "folder-cloud", "nozaos-cloud/onedrive")])
        # Files looks for the tag by this very name.
        self.assertIn("<bookmark:icon ", after)

    def test_a_file_without_a_line_break_at_the_end(self):
        path = self.with_places(USED.rstrip("\n"))
        self.assertTrue(places.add("onedrive", "OneDrive", "file:///home/an/OneDrive"))
        after = path.read_text(encoding="utf-8")
        self.assertTrue(after.endswith(" </bookmark>\n</xbel>"))
        self.assertEqual(len(entries(after)), 3)

    def test_the_files_permissions_stay(self):
        path = self.with_places(USED)
        os.chmod(path, 0o600)
        places.add("onedrive", "OneDrive", "file:///home/an/OneDrive")
        self.assertEqual(support.mode(path), 0o600)
        self.assertEqual([name for name in os.listdir(path.parent) if name.startswith(".user-places")], [])


class Refusing(support.CloudTestCase):
    def test_a_file_with_two_xml_lines_is_left_alone(self):
        # What KDE's fault leaves behind; nozaos-user-updates repairs it.
        broken = "<!-- comment -->\n" + USED
        path = self.with_places(broken)
        self.assertFalse(places.add("onedrive", "OneDrive", "file:///home/an/OneDrive"))
        self.assertEqual(path.read_text(encoding="utf-8"), broken)

    def test_a_file_that_is_not_xml_is_left_alone(self):
        for text in ("", "not xml at all", USED.replace("</xbel>", ""), "<html></html>\n"):
            with self.subTest(text=text[:20]):
                path = self.with_places(text)
                self.assertFalse(places.add("onedrive", "OneDrive", "file:///home/an/OneDrive"))
                self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_no_file_and_none_to_start_from(self):
        self.assertFalse(places.add("onedrive", "OneDrive", "file:///home/an/OneDrive"))
        self.assertFalse(self.places.exists())
        self.assertTrue(places.remove("onedrive"))
        self.assertFalse(self.places.exists())

    def test_no_file_starts_from_the_one_new_accounts_get(self):
        skel = self.folder / "skel" / "user-places.xbel"
        skel.parent.mkdir()
        skel.write_text(support.NEW_PLACES.read_text(encoding="utf-8"), encoding="utf-8")
        with support.mock.patch.dict(os.environ, {"NOZAOS_CLOUD_SKEL": str(skel)}):
            self.assertTrue(places.add("onedrive", "OneDrive", "file:///home/an/OneDrive"))
        after = self.places.read_text(encoding="utf-8")
        self.assertEqual(after.split("\n")[0], '<?xml version="1.0" encoding="UTF-8"?>')
        self.assertIn("<UDI>/org/kde/fstab/overlay/</UDI>", after)
        self.assertTrue(places.has("onedrive"))


class Removing(support.CloudTestCase):
    def test_taking_it_out_gives_the_file_back_as_it_was(self):
        for text in (USED, USED.rstrip("\n"), support.NEW_PLACES.read_text(encoding="utf-8")):
            with self.subTest(length=len(text)):
                path = self.with_places(text)
                places.add("onedrive", "OneDrive", "file:///home/an/OneDrive")
                places.add("dropbox", "Dropbox", "file:///home/an/Dropbox")
                self.assertTrue(places.remove("dropbox"))
                self.assertTrue(places.remove("onedrive"))
                self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_only_its_own_entry_goes(self):
        path = self.with_places(USED)
        places.add("onedrive", "OneDrive", "file:///home/an/OneDrive")
        places.add("onedrive-2", "OneDrive 2", "file:///home/an/OneDrive%202")
        self.assertTrue(places.remove("onedrive"))
        after = path.read_text(encoding="utf-8")
        self.assertEqual([entry[3] for entry in entries(after)], ["1766473200/0", "1766473200/7", "nozaos-cloud/onedrive-2"])
        self.assertFalse(places.has("onedrive"))
        self.assertTrue(places.has("onedrive-2"))

    def test_an_entry_files_has_written_out_again_its_own_way(self):
        # Files rewrites the whole file when the person changes the sidebar.
        block = ('<bookmark href="file:///home/an/OneDrive"><title>My cloud</title><info>'
                 '<metadata owner="http://freedesktop.org"><bookmark:icon name="folder-cloud"/></metadata>'
                 '<metadata owner="http://www.kde.org">\n      <ID>nozaos-cloud/onedrive</ID>\n<IsHidden>false</IsHidden>'
                 '</metadata></info></bookmark>\n')
        path = self.with_places(USED.replace("</xbel>", block + "</xbel>"))
        self.assertTrue(places.has("onedrive"))
        self.assertTrue(places.remove("onedrive"))
        self.assertEqual(path.read_text(encoding="utf-8"), USED)

    def test_an_entry_the_person_made_is_never_removed(self):
        path = self.with_places(USED)
        self.assertTrue(places.remove("onedrive"))
        self.assertEqual(path.read_text(encoding="utf-8"), USED)

    def test_a_name_is_not_a_pattern(self):
        path = self.with_places(USED)
        places.add("onedrive-2", "OneDrive 2", "file:///home/an/OneDrive%202")
        before = path.read_text(encoding="utf-8")
        self.assertTrue(places.remove("onedrive"))
        self.assertTrue(places.remove("onedrive.2"))
        self.assertEqual(path.read_text(encoding="utf-8"), before)


if __name__ == "__main__":
    support.unittest.main()
