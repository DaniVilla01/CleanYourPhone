"""Single source of truth helpers for debloat_list.json."""

import json

VALID_RISKS = ("low", "medium", "high")


class DebloatListError(ValueError):
    """Raised when debloat_list.json does not follow the expected schema."""


def validate_debloat_list(data):
    """Validates the structure of the debloat database and returns it."""
    if not isinstance(data, dict) or not data:
        raise DebloatListError("Debloat list must be a non-empty JSON object")

    for brand, info in data.items():
        if not isinstance(info, dict):
            raise DebloatListError(f"Profile '{brand}' must be an object")
        packages = info.get("packages")
        if not isinstance(packages, list):
            raise DebloatListError(f"Profile '{brand}' must contain a 'packages' list")
        seen = set()
        for pkg in packages:
            if not isinstance(pkg, dict):
                raise DebloatListError(f"Profile '{brand}' has a non-object package entry")
            pkg_id = pkg.get("id")
            if not isinstance(pkg_id, str) or not pkg_id.strip():
                raise DebloatListError(f"Profile '{brand}' has a package without a valid 'id'")
            if pkg_id in seen:
                raise DebloatListError(f"Duplicate package '{pkg_id}' in profile '{brand}'")
            seen.add(pkg_id)
            risk = pkg.get("risk", "low")
            if risk not in VALID_RISKS:
                raise DebloatListError(
                    f"Package '{pkg_id}' has invalid risk '{risk}' "
                    f"(expected one of {', '.join(VALID_RISKS)})"
                )
    return data


def load_debloat_list(path):
    with open(path, "r", encoding="utf-8") as f:
        return validate_debloat_list(json.load(f))


def brand_targets(brand):
    """Profiles to apply for a detected/selected brand ('global' always first)."""
    brand = (brand or "global").lower()
    if brand == "global":
        return ["global"]
    return ["global", brand]


def select_packages(data, brand, include_high=False):
    """Returns the deduplicated packages to process for a brand profile.

    Packages whose risk is 'high' are skipped unless include_high is True.
    Unknown brands fall back to the 'global' profile only.
    """
    brand = (brand or "global").lower()
    if brand not in data:
        brand = "global"

    selected = []
    seen = set()
    for target in brand_targets(brand):
        for pkg in data.get(target, {}).get("packages", []):
            pkg_id = pkg["id"]
            if pkg_id in seen:
                continue
            seen.add(pkg_id)
            if not include_high and pkg.get("risk", "low") == "high":
                continue
            selected.append(pkg)
    return selected


def find_installed_packages(data, installed):
    """Returns the bloatware packages present on the device (deduplicated)."""
    installed = set(installed)
    found = []
    seen = set()
    for brand, info in data.items():
        for pkg in info.get("packages", []):
            if pkg["id"] in installed and pkg["id"] not in seen:
                seen.add(pkg["id"])
                found.append({**pkg, "brand": brand})
    return found
