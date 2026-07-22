"""Declarative dataflow registry.

Each SDMX dataflow has a fixed, ordered list of dimensions. A data query key is
those dimensions joined by dots, with blanks meaning "all values". Historically
each tool hand-built its key with an f-string (``A..PER``, ``......PER..``).

Describing the dimension layout as *data* means ``build_key`` can construct any
key generically, and adding a new dataset becomes a single ``DataflowSpec``
entry instead of a new hand-written module.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DataflowSpec:
    """The structure of one SDMX dataflow, enough to build query keys for it."""

    id: str
    dimensions: list[str]
    description: str = ""
    ref_area_dim: str = "REF_AREA"
    series_dim: str = "SERIES"
    freq_dim: str | None = "FREQ"
    freq_default: str | None = None
    # Extra empty positional slots appended after the last dimension. MDG's
    # working key ends with an extra separator ("......PER.."); we model that
    # explicitly rather than inventing a phantom dimension.
    trailing_blanks: int = 0
    # Which service module handles this flow's output shaping. Informational;
    # lets tooling/CLI route generically without importing every service.
    service: str = "query"
    aliases: tuple[str, ...] = field(default_factory=tuple)


# ---------------------------------------------------------------------------
# Registry. Add a dataset by adding an entry here — no new code needed for
# flows whose output fits the generic query shape.
# ---------------------------------------------------------------------------

DATAFLOWS: dict[str, DataflowSpec] = {
    "DF_UNDATA_WDI": DataflowSpec(
        id="DF_UNDATA_WDI",
        dimensions=["FREQ", "SERIES", "REF_AREA"],
        description=(
            "World Development Indicators — 154 economic/social series, "
            "260 countries (World Bank)"
        ),
        freq_default="A",
        service="wdi",
        aliases=("wdi",),
    ),
    "DF_UNDATA_MDG": DataflowSpec(
        id="DF_UNDATA_MDG",
        dimensions=[
            "FREQ",
            "SERIES",
            "UNIT",
            "LOCATION",
            "AGE_GROUP",
            "SEX",
            "REF_AREA",
            "SOURCE_TYPE",
        ],
        description=(
            "Millennium Development Goals — 94 series, 200+ countries, "
            "2000-2020 (IAEG)"
        ),
        freq_default=None,  # MDG keys leave FREQ blank
        trailing_blanks=1,  # reproduces the original "......PER.." key exactly
        service="mdg",
        aliases=("mdg",),
    ),
    # --- Datasets available in UNdata, ready to enable. The dimension orders
    # below follow the SDMX data structure; verify against a live /datastructure
    # call before relying on positional keys for these. ---
    "DF_SDG_GLH": DataflowSpec(
        id="DF_SDG_GLH",
        dimensions=["FREQ", "SERIES", "REF_AREA"],
        description="SDG Harmonized Global indicators (IAEG-SDGs)",
        freq_default="A",
        aliases=("sdg",),
    ),
    "DF_UNDATA_ENERGY": DataflowSpec(
        id="DF_UNDATA_ENERGY",
        dimensions=["FREQ", "SERIES", "REF_AREA"],
        description="Energy Statistics — production and consumption by commodity (UNSD)",
        freq_default="A",
        aliases=("energy",),
    ),
    "DF_UNData_UIS": DataflowSpec(
        id="DF_UNData_UIS",
        dimensions=["FREQ", "SERIES", "REF_AREA"],
        description="Education Statistics — UNESCO Institute for Statistics",
        freq_default="A",
        aliases=("uis", "education"),
    ),
    "DF_UNData_UNFCC": DataflowSpec(
        id="DF_UNData_UNFCC",
        dimensions=["FREQ", "SERIES", "REF_AREA"],
        description="Greenhouse Gas Emissions — UNFCCC data",
        freq_default="A",
        aliases=("unfccc", "emissions"),
    ),
    "DF_UNDATA_COUNTRYDATA": DataflowSpec(
        id="DF_UNDATA_COUNTRYDATA",
        dimensions=["FREQ", "SERIES", "REF_AREA"],
        description="Comprehensive UN country statistics (UNSD)",
        freq_default="A",
        aliases=("countrydata",),
    ),
    "DF_UNData_EnergyBalance": DataflowSpec(
        id="DF_UNData_EnergyBalance",
        dimensions=["FREQ", "SERIES", "REF_AREA"],
        description="Energy Balance — supply and use by commodity (UNSD)",
        freq_default="A",
        aliases=("energybalance",),
    ),
}


def resolve(flow_ref: str) -> DataflowSpec | None:
    """Look up a spec by id or alias (case-insensitive on aliases)."""
    if flow_ref in DATAFLOWS:
        return DATAFLOWS[flow_ref]
    low = flow_ref.lower()
    for spec in DATAFLOWS.values():
        if low in spec.aliases:
            return spec
    return None


def build_key(
    spec: DataflowSpec,
    *,
    ref_area: str | None = None,
    series: str | None = None,
    freq: str | None = None,
    **dims: str,
) -> str:
    """Build an SDMX dimension key for ``spec``.

    Values are placed by dimension *name* into their positional slot; anything
    unspecified stays blank ("all values"). ``freq`` falls back to the spec's
    ``freq_default`` when not given.

    Examples
    --------
    WDI, Peru:  build_key(WDI, ref_area="PER")            -> "A..PER"
    MDG, Peru:  build_key(MDG, ref_area="PER")            -> "......PER.."
    """
    values: dict[str, str] = {}

    if spec.freq_dim:
        resolved_freq = freq if freq is not None else spec.freq_default
        if resolved_freq:
            values[spec.freq_dim] = resolved_freq
    if series is not None:
        values[spec.series_dim] = series
    if ref_area is not None:
        values[spec.ref_area_dim] = ref_area.upper()
    # Explicit per-dimension overrides (e.g. SEX="F").
    values.update(dims)

    parts = [values.get(dim, "") for dim in spec.dimensions]
    parts.extend([""] * spec.trailing_blanks)
    return ".".join(parts)
