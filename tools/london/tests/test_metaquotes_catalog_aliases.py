import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_catalog_uses_metaquotes_demo_index_symbols():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    marker = '<script id="mt5Catalog" type="application/json">'
    payload = html.split(marker, 1)[1].split("</script>", 1)[0]
    catalog = json.loads(payload)

    assert catalog["indices"] == {
        "GER40": "DE40",
        "NAS100": "USTEC",
        "SPX": "US500",
        "US30": "US30",
    }
    symbols = catalog["forex"] + list(catalog["indices"].values()) + list(catalog["commodities"].values())
    assert len(symbols) == 33
    assert len(set(symbols)) == 33
