import pytest


def _build_minimal_pdf(lines: list[str]) -> bytes:
    """Hand-build a one-page PDF so fixtures don't depend on a Playwright/Chromium install."""
    text_ops = "".join(f"({line}) Tj T*\n" for line in lines)
    stream = f"BT\n/F1 12 Tf\n14 TL\n72 720 Td\n{text_ops}ET".encode("latin-1")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>"
        ),
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"

    xref_at = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n".encode()
    out += f"startxref\n{xref_at}\n%%EOF\n".encode()
    return bytes(out)


@pytest.fixture
def pdf_factory(tmp_path):
    def make(lines: list[str], name: str = "fixture.pdf"):
        path = tmp_path / name
        path.write_bytes(_build_minimal_pdf(lines))
        return path

    return make


@pytest.fixture
def tailored_data():
    return {
        "name": "Ada Lovelace",
        "email": "ada@example.com",
        "phone": "+15551234567",
        "linkedin": "https://linkedin.com/in/ada-lovelace",
        "sections": [
            {"title": "Summary", "content": "Engineer focused on analytical computation."},
            {"title": "Skills", "items": ["Python", "Algorithms", "Mathematics", "Notation"]},
            {
                "title": "Experience",
                "jobs": [
                    {
                        "title": "Engineer",
                        "company": "Analytical Co",
                        "dates": "Nov 2024 - Present",
                        "bullets": [
                            "Wrote the first published algorithm.",
                            "Documented the analytical engine.",
                        ],
                    }
                ],
            },
            {"title": "Education", "items": ["B.Tech in Computer Science - NIT (2013 - 2017)"]},
        ],
    }
