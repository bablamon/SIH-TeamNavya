"""Shared bits for the Navitaire dotREZ carriers (SpiceJet, Akasa).

Both return the same shape -- journeys referencing a `faresAvailable` table whose
passengerFares carry an itemised `serviceCharges` list -- but they encode the
charge type differently: Akasa uses strings ("FarePrice"/"Tax"/"TravelFee"),
SpiceJet uses ints (0/5/4). One splitter, parameterised by the encoding.

These two are the only sources that itemise statutory charges, so they are what
makes the udf / security_fee / gst columns fillable at all.
"""
from __future__ import annotations

UDF_CODES = {"UDF", "DUDF"}
SECURITY_CODES = {"ASF"}


def split_charges(fare_value: dict, *, fare_types, tax_types) -> dict:
    """Sum a fare's serviceCharges into base / udf / security / gst / other.

    `fare_types` and `tax_types` are the sets of `type` values that mean
    "this is the base fare" and "this is tax", in that source's encoding.
    """
    out = {"base": 0.0, "udf": 0.0, "security": 0.0, "gst": 0.0, "other": 0.0}
    for fare in fare_value.get("fares") or [fare_value]:
        for pf in fare.get("passengerFares") or []:
            for sc in pf.get("serviceCharges") or []:
                amt = sc.get("amount") or 0.0
                typ, code = sc.get("type"), sc.get("code")
                if typ in fare_types:
                    out["base"] += amt
                elif typ in tax_types:
                    out["gst"] += amt
                elif code in UDF_CODES:
                    out["udf"] += amt
                elif code in SECURITY_CODES:
                    out["security"] += amt
                else:
                    out["other"] += amt
    return out
