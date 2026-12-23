"""Read-only GBIF species/occurrence search; no account or download job needed."""

import datetime
import json
import math
import re
import threading
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.gbif.org/v1/"
BACKBONE = "d7dddbf4-2cf0-4f39-9b2a-bb099caae36c"


class GbifClient:
    def __init__(self, cancelled=None):
        self.cancelled = cancelled if cancelled is not None else threading.Event()

    def check_cancelled(self):
        if self.cancelled.is_set():
            raise InterruptedError("GBIF request cancelled")

    def request(self, endpoint, params):
        url = API + endpoint + "?" + urllib.parse.urlencode(params)
        for attempt in range(3):
            self.check_cancelled()
            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "QMaxent/0.1.7.2 (QGIS GBIF occurrence client)",
                    "Accept": "application/json",
                },
            )
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    body = response.read()
                self.check_cancelled()
                return json.loads(body.decode("utf-8"))
            except urllib.error.HTTPError as exc:
                if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                    raise RuntimeError(f"GBIF HTTP {exc.code}: {exc.reason}") from exc
                try:
                    delay = min(30, max(1, int(exc.headers.get("Retry-After", "2"))))
                except (TypeError, ValueError):
                    delay = 2
                self.cancelled.wait(delay)
        raise RuntimeError("GBIF request failed")

    def search_species(self, query):
        query = query.strip()
        if not query:
            raise ValueError("Enter a scientific or Korean name.")
        params = {"q": query, "datasetKey": BACKBONE, "limit": 50}
        if re.search("[가-힣]", query):
            params["qField"] = "VERNACULAR"
        payload = self.request("species/search", params)
        rows, seen = [], set()
        for row in payload.get("results", []):
            key = row.get("acceptedKey") or row.get("nubKey") or row.get("key")
            if key is None or key in seen:
                continue
            seen.add(key)
            korean = [
                v.get("vernacularName", "")
                for v in row.get("vernacularNames", [])
                if v.get("language") in ("kor", "ko")
            ]
            rows.append(
                {
                    "taxon_key": int(key),
                    "name": row.get("accepted") or row.get("scientificName", ""),
                    "matched_name": row.get("scientificName", ""),
                    "canonical_name": row.get("canonicalName", ""),
                    "korean": ", ".join(dict.fromkeys(korean)),
                    "rank": row.get("rank", ""),
                    "status": row.get("taxonomicStatus", ""),
                }
            )
        rows.sort(
            key=lambda row: (
                row["canonical_name"].casefold() != query.casefold(),
                row["rank"] != "SPECIES",
                row["status"] != "ACCEPTED",
                row["name"],
            )
        )
        return rows

    def occurrences(self, config, progress=None):
        start = datetime.date.fromisoformat(config["start_date"])
        end = datetime.date.fromisoformat(config["end_date"])
        if start > end:
            raise ValueError("Start date must not be after end date.")
        maximum = int(config.get("maximum", 5000))
        if not 1 <= maximum <= 100000:
            raise ValueError("Maximum records must be between 1 and 100000.")
        params = {
            "taxonKey": int(config["taxon_key"]),
            "hasCoordinate": "true",
            "hasGeospatialIssue": "false",
            "occurrenceStatus": "PRESENT",
            "eventDate": f"{start.isoformat()},{end.isoformat()}",
            "geometry": config["geometry"],
        }
        if config.get("basis"):
            params["basisOfRecord"] = config["basis"]
        rows, seen, offset, total = [], set(), 0, 0
        skipped = 0
        while offset < maximum:
            self.check_cancelled()
            size = min(300, maximum - offset)
            page = self.request("occurrence/search", dict(params, limit=size, offset=offset))
            total = int(page.get("count", 0))
            records = page.get("results", [])
            for row in records:
                try:
                    lon, lat = float(row["decimalLongitude"]), float(row["decimalLatitude"])
                    if not (
                        math.isfinite(lon)
                        and math.isfinite(lat)
                        and -180 <= lon <= 180
                        and -90 <= lat <= 90
                    ):
                        raise ValueError("invalid coordinates")
                except (KeyError, TypeError, ValueError):
                    skipped += 1
                    continue
                key = str(row.get("key") or row.get("gbifID") or "")
                if key and key in seen:
                    continue
                if key:
                    seen.add(key)
                rows.append(row)
            offset += len(records)
            if progress:
                target = min(total, maximum)
                progress(
                    int(min(99, offset * 100 / max(1, target))), f"GBIF: {len(rows):,} / {target:,}"
                )
            if page.get("endOfRecords") or not records:
                break
        self.check_cancelled()
        return {
            "records": rows,
            "total": total,
            "examined": offset,
            "skipped": skipped,
            "truncated": total > maximum,
            "parameters": params,
            "retrieved_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
