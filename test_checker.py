import json
import os
import sys
import unittest
from unittest import mock

from doa_rr_check import cli


class Capture:
    def __init__(self):
        self.value = ""

    def write(self, text):
        self.value += text

    def flush(self):
        pass


class CheckerTests(unittest.TestCase):
    def verdict(self, data, expected):
        error, result = cli.parse(data)
        self.assertEqual("error " + error if error else result, expected)
        out, err = Capture(), Capture()
        with mock.patch.object(cli, "read_path", return_value=(None, data)), mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err):
            status = cli.main(["input"])
        self.assertEqual(out.value, expected + "\n")
        self.assertEqual(err.value, "")
        self.assertEqual(status, 1 if error else 0)

    def invoke(self, args):
        out, err = Capture(), Capture()
        with mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err):
            status = cli.main(args)
        return status, out.value, err.value

    def sample_md5(self, name, expected):
        pipe = os.popen("python3 -B -m doa_rr_check samples/" + name + ".txt | md5sum")
        digest = pipe.read().split()[0]
        self.assertIsNone(pipe.close())
        self.assertEqual(digest, expected)

    def test_clean_stdout_md5(self):
        self.sample_md5("clean", "fcf9d57109e7b3464d8e4848ebfc60bf")

    def test_failing_stdout_md5(self):
        self.sample_md5("failing", "7ca8cdbcf0efa6849f4400f019be212f")

    def test_help_short(self):
        with mock.patch.object(cli.os, "open") as opened:
            status, out, err = self.invoke(["-h"])
        self.assertEqual((status, err), (0, ""))
        self.assertIn(cli.DESCRIPTION, out)
        opened.assert_not_called()

    def test_help_long(self):
        self.assertEqual(self.invoke(["--help"]), self.invoke(["-h"]))

    def test_help_columns_40_and_80(self):
        with mock.patch.object(os, "environ", {"COLUMNS": "40"}):
            narrow = " ".join(self.invoke(["--help"])[1].split())
        with mock.patch.object(os, "environ", {"COLUMNS": "80"}):
            wide = " ".join(self.invoke(["--help"])[1].split())
        self.assertEqual(narrow, wide)
        self.assertIn(cli.DESCRIPTION, narrow)

    def test_usage_no_args(self):
        self.assertEqual(self.invoke([]), (2, "", "usage: doa-rr-check <file>\n"))

    def test_usage_two_paths(self):
        with mock.patch.object(cli.os, "open") as opened:
            self.assertEqual(self.invoke(["a", "b"]), (2, "", "usage: doa-rr-check <file> a b\n"))
        opened.assert_not_called()

    def test_usage_flag_with_newline(self):
        self.assertEqual(self.invoke(["-x\ny"]), (2, "", "usage: doa-rr-check <file> -x\\ny\n"))

    def test_unknown_flag_not_opened(self):
        with mock.patch.object(cli.os, "open") as opened:
            self.assertEqual(self.invoke(["--unknown"])[0], 2)
        opened.assert_not_called()

    def test_missing_path_newline_unreadable(self):
        with mock.patch.object(cli.os, "lstat", side_effect=OSError):
            self.assertEqual(self.invoke(["missing\nfile"]), (1, "error unreadable: missing\\nfile\n", ""))

    def test_directory_unreadable(self):
        self.assertEqual(self.invoke(["samples"]), (1, "error unreadable: samples\n", ""))

    def test_symlink(self):
        with mock.patch.object(cli.os, "lstat", return_value=mock.Mock(st_mode=0o120777)), mock.patch.object(cli.os, "open") as opened:
            self.assertEqual(self.invoke(["a\nb"]), (1, "error symlink: a\\nb\n", ""))
        opened.assert_not_called()

    def module_check(self, module):
        for name, expected in (("clean", 'doa 0 1 1 "text/plain" 1\n'), ("failing", "error bad-alphabet\n")):
            pipe = os.popen("python3 -B -m " + module + " samples/" + name + ".txt")
            self.assertEqual(pipe.read(), expected)
            result = pipe.close()
            self.assertEqual(result, None if name == "clean" else 256)

    def test_module_main(self):
        self.module_check("doa_rr_check")

    def test_module_cli(self):
        self.module_check("doa_rr_check.cli")


OK = 'doa 0 1 1 "" 0'
CLEAN = 'doa 0 1 1 "text/plain" 1'
CASES = {
"clean_sample": (b'0 1 1 "text/plain" AA==\n', CLEAN),
"failing_sample_dash": (b'0 1 1 "text/plain" -\n', 'error bad-alphabet'),
"no_trailing_lf": (b'0 1 1 "text/plain" AA==', CLEAN),
"enterprise_00_prints_0": (b'00 1 1 ""', OK),
"enterprise_zero_passes": (b'0 1 1 ""', OK),
"enterprise_max": (b'4294967295 1 1 ""', 'doa 4294967295 1 1 "" 0'),
"enterprise_ten_digit_one": (b'0000000001 1 1 ""', 'doa 1 1 1 "" 0'),
"enterprise_4294967296_bad_range": (b'4294967296 1 1 ""', 'error bad-range'),
"enterprise_eleven_digits_bad_length": (b'10000000000 1 1 ""', 'error bad-length'),
"enterprise_eleven_zeros_bad_length": (b'00000000000 1 1 ""', 'error bad-length'),
"enterprise_plus_bad_digits": (b'+1 1 1 ""', 'error bad-digits'),
"enterprise_minus_bad_digits": (b'-1 1 1 ""', 'error bad-digits'),
"leading_doa_bad_digits": (b'DOA 0 1 1 ""', 'error bad-digits'),
"leading_doa_lower_bad_digits": (b'doa 0 1 1 ""', 'error bad-digits'),
"type_zero_bad_type": (b'0 0 1 ""', 'error bad-type'),
"type_00_bad_type": (b'0 00 1 ""', 'error bad-type'),
"type_ten_zeros_bad_type": (b'0 0000000000 1 ""', 'error bad-type'),
"type_100000_passes": (b'0 100000 1 ""', 'doa 0 100000 1 "" 0'),
"type_max_passes": (b'0 4294967295 1 ""', 'doa 0 4294967295 1 "" 0'),
"type_4294967296_bad_range": (b'0 4294967296 1 ""', 'error bad-range'),
"type_eleven_digits_bad_length": (b'0 10000000000 1 ""', 'error bad-length'),
"type_eleven_zeros_bad_length_not_bad_type": (b'0 00000000000 1 ""', 'error bad-length'),
"type_letters_bad_digits": (b'0 abc 1 ""', 'error bad-digits'),
"type_zero_hides_later_bad_length": (b'0 0 9999 ""', 'error bad-type'),
"location_0_bad_location": (b'0 1 0 ""', 'error bad-location'),
"location_00_bad_location": (b'0 1 00 ""', 'error bad-location'),
"location_000_bad_location": (b'0 1 000 ""', 'error bad-location'),
"location_255_bad_location": (b'0 1 255 ""', 'error bad-location'),
"location_001_prints_1": (b'0 1 001 ""', OK),
"location_08_prints_8": (b'0 1 08 ""', 'doa 0 1 8 "" 0'),
"location_254_passes": (b'0 1 254 ""', 'doa 0 1 254 "" 0'),
"location_4_199_and_200_pass": [(('0 1 %d ""' % n).encode(), 'doa 0 1 %d "" 0' % n) for n in (4, 199, 200)],
"location_256_bad_range": (b'0 1 256 ""', 'error bad-range'),
"location_0255_bad_length": (b'0 1 0255 ""', 'error bad-length'),
"location_1000_bad_length": (b'0 1 1000 ""', 'error bad-length'),
"location_letters_bad_digits": (b'0 1 abc ""', 'error bad-digits'),
"location_0_hides_unclosed_string": (b'0 1 0 "', 'error bad-location'),
"one_field_bad_shape": (b'0', 'error bad-shape'),
"empty_bad_shape": (b'', 'error bad-shape'),
"whitespace_only_bad_shape": (b' \t\r\n', 'error bad-shape'),
"two_fields_bad_shape": (b'0 1', 'error bad-shape'),
"three_fields_bad_shape": (b'0 1 1', 'error bad-shape'),
"three_fields_trailing_space_bad_shape": (b'0 1 1 ', 'error bad-shape'),
"empty_media_and_empty_data": (b'0 1 1 ""', OK),
"tab_separators": (b'0\t1\t1\t""\tAA==', 'doa 0 1 1 "" 1'),
"crlf_separators": (b'0\r\n1\r\n1\r\n""\r\nAA==', 'doa 0 1 1 "" 1'),
"repeated_separators": (b'0\t\t1   1\t""', OK),
"paren_before_enterprise_bad_shape": (b'(0 1 1 ""', 'error bad-shape'),
"paren_inside_number_bad_shape": [(b'0 1( 1 ""', 'error bad-shape'), (b'0 1\\( 1 ""', 'error bad-digits')],
"semicolon_before_media_bad_shape": (b'0 1 1 ;x', 'error bad-shape'),
"semicolon_inside_quotes_passes": (b'0 1 1 "a;b" AA==', 'doa 0 1 1 "a;b" 1'),
"semicolon_in_unquoted_media_bad_shape": (b'0 1 1 a;b', 'error bad-shape'),
"semicolon_in_base64_bad_alphabet": (b'0 1 1 "" ;', 'error bad-alphabet'),
"paren_in_base64_bad_alphabet": (b'0 1 1 "" (', 'error bad-alphabet'),
"paren_inside_quotes_passes": (b'0 1 1 "a(b)"', 'doa 0 1 1 "a(b)" 0'),
"unquoted_escaped_paren": (b'0 1 1 a\\(b', 'doa 0 1 1 "a(b" 0'),
"unclosed_quote_bad_string": (b'0 1 1 "a;', 'error bad-string'),
"raw_quote_in_unquoted_bad_string": (b'0 1 1 a"', 'error bad-string'),
"quote_after_closer_bad_alphabet": (b'0 1 1 "a""', 'error bad-alphabet'),
"escaped_quote_inside": (b'0 1 1 "a\\"b"', 'doa 0 1 1 ' + json.dumps('a"b') + ' 0'),
"escaped_closer_is_bad_string": (b'0 1 1 "a\\"', 'error bad-string'),
"dangling_backslash_bad_escape": (b'0 1 1 a\\', 'error bad-escape'),
"escape_256_bad_escape": (b'0 1 1 \\256', 'error bad-escape'),
"escape_999_bad_escape": (b'0 1 1 \\999', 'error bad-escape'),
"escape_two_digits_bad_escape": (b'0 1 1 \\12', 'error bad-escape'),
"escape_000_prints_unicode_escape": (b'0 1 1 \\000', 'doa 0 1 1 ' + json.dumps(chr(0)) + ' 0'),
"escape_008_prints_short_backspace": (b'0 1 1 \\008', 'doa 0 1 1 ' + json.dumps(chr(8)) + ' 0'),
"escape_032_is_space": (b'0 1 1 \\032', 'doa 0 1 1 " " 0'),
"unquoted_backslash_space_joins": (b'0 1 1 text/\\ plain', 'doa 0 1 1 "text/ plain" 0'),
"quoted_backslash_octet": (b'0 1 1 "\\\\"', 'doa 0 1 1 ' + json.dumps(chr(92)) + ' 0'),
"unquoted_high_byte_bad_octet": (b'0 1 1 ' + bytes([128]), 'error bad-octet'),
"quoted_high_byte_bad_octet": (b'0 1 1 "' + bytes([128]) + b'"', 'error bad-octet'),
"quoted_escaped_high_byte": (b'0 1 1 "\\' + bytes([128]) + b'"', 'doa 0 1 1 ' + json.dumps(chr(128)) + ' 0'),
"quoted_vertical_tab_bad_octet": (b'0 1 1 "\x0b"', 'error bad-octet'),
"crlf_inside_quotes": (b'0 1 1 "\r\n"', 'doa 0 1 1 ' + json.dumps('\r\n') + ' 0'),
"media_255_passes": (b'0 1 1 ' + b'a'*255, 'doa 0 1 1 ' + json.dumps('a'*255) + ' 0'),
"media_256_bad_media": (b'0 1 1 ' + b'a'*256, 'error bad-media'),
"media_256_with_later_bad_escape": (b'0 1 1 ' + b'a'*256 + b'\\', 'error bad-escape'),
"unquoted_media": (b'0 1 1 text/plain AA==', CLEAN),
"base64_glued_to_closer": (b'0 1 1 "text/plain"AA==', CLEAN),
"whitespace_around_padding": (b'0 1 1 "" A A = =', 'doa 0 1 1 "" 1'),
"aaaa_three_octets": (b'0 1 1 "" AAAA', 'doa 0 1 1 "" 3'),
"one_pad_two_octets": (b'0 1 1 "" AAA=', 'doa 0 1 1 "" 2'),
"spare_bits_pass": (b'0 1 1 "" AB==', 'doa 0 1 1 "" 1'),
"plus_and_slash": (b'0 1 1 "" +/+/', 'doa 0 1 1 "" 3'),
"plus_in_enterprise_bad_digits": (b'+ 1 1 ""', 'error bad-digits'),
"single_alphabet_char_bad_padding": (b'0 1 1 "" A', 'error bad-padding'),
"three_equals_bad_padding": (b'0 1 1 "" A===', 'error bad-padding'),
"four_equals_bad_padding": (b'0 1 1 "" ====', 'error bad-padding'),
"equals_in_middle_bad_padding": (b'0 1 1 "" AA=A', 'error bad-padding'),
"lone_equals_bad_padding": (b'0 1 1 "" =', 'error bad-padding'),
"two_equals_bad_padding": (b'0 1 1 "" ==', 'error bad-padding'),
"underscore_bad_alphabet": (b'0 1 1 "" _', 'error bad-alphabet'),
"dot_bad_alphabet": (b'0 1 1 "" .', 'error bad-alphabet'),
"vertical_tab_in_number_bad_digits": (b'0\x0b 1 1 ""', 'error bad-digits'),
"vertical_tab_in_data_bad_alphabet": (b'0 1 1 "" \x0b', 'error bad-alphabet'),
"whitespace_only_data_is_empty": (b'0 1 1 "" \t\r\n', OK),
"cap_bytes_of_a_are_bad_digits": (b'A'*262144, 'error bad-digits'),
"cap_plus_one_too_large": (b'A'*262145, 'error too-large'),
"data_65535_passes": (b'0 1 1 "" ' + b'A'*87380, 'doa 0 1 1 "" 65535'),
"data_65536_bad_data": (b'0 1 1 "" ' + b'A'*87380 + b'AA==', 'error bad-data'),
}


def make_test(cases):
    def test(self):
        for data, expected in cases:
            with self.subTest(data=data[:100]):
                self.verdict(data, expected)
    return test


for name, case in CASES.items():
    setattr(CheckerTests, 'test_' + name, make_test(case if isinstance(case, list) else [case]))
