"""Small in-memory track fixtures; no local tracks, browser or extractor."""

import io
from pathlib import Path
import stat
import sys
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import export_checks as ex
import scope_review

HEADER = (
    '<gpx xmlns="http://www.topografix.com/GPX/1/1" creator="fixture" version="1.1">'
)
A = '<trkpt lat="0" lon="0.001"/>'
B = '<trkpt lat="0.5" lon="-0.001"/>'
GPX = HEADER + "<trk><trkseg>" + A + B + "</trkseg></trk></gpx>"
CHECK = {
    "segments": [2],
    "anchors": [{"segment": 1, "point": 2, "lat": "0.50", "lon": "-0.001"}],
}


def package(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name, content in files:
            z.writestr(name, content)
    return out.getvalue()


class GpxExport(unittest.TestCase):
    def test_ordered_segments_and_fields(self):
        richer = GPX.replace(
            "<trk>", '<wpt lat="-90" lon="-180"><ele>0</ele></wpt><trk>'
        ).replace(
            "</trk>",
            '<trkseg><trkpt lat="90" lon="20"><ele>-4.6</ele>'
            "<time>2024-02-29T01:00:00.8Z</time></trkpt>" + A + B + "</trkseg></trk>",
        )
        rule = dict(
            CHECK,
            format="gpx",
            tracks=1,
            segments=[2, 3],
            times=1,
            elevations=2,
            waypoints=1,
        )
        self.assertTrue(scope_review.verified({"verify": rule}))
        self.assertFalse(scope_review.verified({"verify": {"format": "gpx"}}))
        ex.validate(richer.encode("utf-8-sig"), rule)
        for wrong in [
            {"times": 0},
            {"tracks": True},
            {"elevations": 1},
            {"waypoints": 0},
            {"segments": [3, 2]},
            {"forbidden": ["wpt"]},
            {"anchors": [{"segment": 1, "point": 1, "lat": "0", "lon": "2"}]},
        ]:
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                ex.validate(richer.encode(), rule | wrong)

    def test_reject_wrong_structure_and_xml_boundaries(self):
        rule = dict(format="gpx", segments=[2], forbidden=["owner"])
        for bad in [
            "{}",
            GPX.replace("GPX/1/1", "bad"),
            GPX.replace("trkpt", "rtept"),
            GPX.replace("0.5", "NaN"),
            GPX.replace("-0.001", "180"),
            GPX.replace(
                A, '<trkpt lat="0" lon="1"><time>2023-02-29T10:00:00Z</time></trkpt>'
            ),
            GPX.replace(A, '<trkpt lat="0" lon="1"><ele>Inf</ele></trkpt>'),
            GPX.replace(
                "</gpx>",
                '<extensions xmlns:x="urn:fixture"><x:Owner/></extensions></gpx>',
            ),
            GPX.replace(A, '<trkpt xmlns="urn:other" lat="0" lon="1"/>'),
            '<?xml version="1.0" encoding="UTF-16"?>' + GPX,
            "<!DOCTYPE gpx>" + GPX,
            GPX + "</gpx>",
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ex.validate(bad.encode(), rule)

    def test_exact_zip_members_and_shared_limits(self):
        specs = {"A.gpx": CHECK, "B.gpx": {"segments": [2]}}
        rule = {"format": "gpx-zip", "forbidden": ["name"], "times": 0, "files": specs}
        valid = [("A.gpx", GPX), ("B.gpx", GPX.replace(A, B))]
        payload = package(valid)
        self.assertTrue(scope_review.verified({"verify": rule}))
        ex.validate(payload, rule)
        link = zipfile.ZipInfo("B.gpx")
        link.external_attr = stat.S_IFLNK << 16
        for raw in [
            GPX.encode(),
            payload[:-1],
            package(valid[:1]),
            package([valid[0], ("B.gpx", "not a track")]),
            package([valid[0], (link, GPX)]),
            package([valid[0], ("../B.gpx", GPX)]),
            package(
                [valid[0], ("B.gpx", GPX.replace("<trk>", "<trk><name>private</name>"))]
            ),
            package([("A.gpx", GPX.replace(A + B, B + A)), valid[1]]),
        ]:
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                ex.validate(raw, rule)
        padded = package([("A.gpx", GPX + " " * 900), ("B.gpx", GPX)])
        with (
            patch.object(ex, "LIMIT", 1200),
            self.assertRaisesRegex(ValueError, "解压总量"),
        ):
            ex.validate(padded, rule)
