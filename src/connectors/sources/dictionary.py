"""Free Dictionary API connector with curated word list."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx

from connectors.base import Connector, ConnectorResult

BASE_URL = "https://api.dictionaryapi.dev/api/v2/entries/en"

WORDS = [
    "aberration", "acumen", "admonish", "aesthetic", "affable",
    "amalgamate", "ambiguous", "ameliorate", "anachronism", "anomaly",
    "antipathy", "apocryphal", "arbitrary", "arcane", "arduous",
    "ascetic", "assiduous", "audacious", "auspicious", "avarice",
    "bellicose", "benevolent", "besmirch", "bombastic", "bucolic",
    "cacophony", "cadence", "callous", "candor", "capricious",
    "castigate", "catalyst", "caustic", "circumspect", "clandestine",
    "cogent", "commensurate", "compendium", "concomitant", "conflagration",
    "conundrum", "copious", "corroborate", "cosmopolitan", "credulous",
    "crescendo", "cursory", "dearth", "debacle", "decorum",
    "deference", "defunct", "deleterious", "demagogue", "demure",
    "denigrate", "derelict", "desiccate", "despot", "diaphanous",
    "dichotomy", "didactic", "diffident", "dilapidated", "dilettante",
    "discordant", "disparate", "disseminate", "dissolution", "dogmatic",
    "ebullient", "eclectic", "edification", "effervescent", "egregious",
    "elegy", "elucidate", "emollient", "empirical", "enervate",
    "enigma", "ennui", "ephemeral", "epistolary", "equanimity",
    "equivocal", "erudite", "esoteric", "ethereal", "euphemism",
    "evanescent", "exacerbate", "exigent", "exonerate", "expedient",
    "facetious", "fallacious", "fastidious", "fatuous", "fecund",
    "felicitous", "fervent", "filibuster", "flagrant", "florid",
    "forbearance", "fortuitous", "fractious", "furtive", "garrulous",
    "germane", "grandiloquent", "gratuitous", "gregarious", "guileless",
    "halcyon", "hapless", "hegemony", "heresy", "histrionic",
    "hubris", "iconoclast", "idiosyncratic", "ignominious", "immutable",
    "impassive", "impecunious", "imperious", "implacable", "impugn",
    "inchoate", "incorrigible", "incredulous", "indolent", "ineffable",
    "inexorable", "ingenuous", "inimical", "inscrutable", "insidious",
    "intransigent", "inundate", "invective", "irascible", "itinerant",
    "jejune", "juxtapose", "laconic", "languid", "largesse",
    "lascivious", "lassitude", "laudable", "litigious", "loquacious",
    "lucid", "lugubrious", "luminous", "machination", "magnanimous",
    "malfeasance", "malleable", "maverick", "mellifluous", "mendacious",
    "mercurial", "meticulous", "milieu", "misanthrope", "mollify",
    "moribund", "mundane", "munificent", "myriad", "nadir",
    "nascent", "nebulous", "nefarious", "neophyte", "nihilism",
    "nonchalant", "nonpareil", "nuance", "obdurate", "obfuscate",
    "obsequious", "obstinate", "obtuse", "omnipotent", "onerous",
    "opaque", "opprobrium", "oscillate", "ostentatious", "palatable",
    "palliate", "panacea", "paradigm", "paragon", "parsimonious",
    "partisan", "pathos", "paucity", "pedagogy", "pedantic",
    "pejorative", "penchant", "penurious", "perfidy", "perfunctory",
    "pernicious", "perspicacious", "pertinacious", "petulant", "philistine",
    "phlegmatic", "pious", "placate", "platitude", "plethora",
    "polemic", "pragmatic", "precarious", "precipitous", "precocious",
    "predilection", "prescient", "presumptuous", "prevaricate", "pristine",
    "probity", "proclivity", "prodigal", "profligate", "prognosticate",
    "prolific", "propensity", "propitious", "prosaic", "proscribe",
    "protean", "providence", "prudent", "puerile", "pugnacious",
    "punctilious", "pusillanimous", "quagmire", "querulous", "quiescent",
    "quintessential", "quixotic", "quotidian", "raconteur", "rancor",
    "rapacious", "recalcitrant", "recondite", "redolent", "refractory",
    "relegate", "remonstrate", "reprobate", "repudiate", "rescind",
    "reticent", "reverie", "ribald", "rife", "risible",
    "ruminate", "rustic", "sacrosanct", "sagacious", "salient",
    "salutary", "sanctimonious", "sanguine", "sardonic", "scintillate",
    "scrupulous", "sedulous", "semaphore", "sententious", "serendipity",
    "servile", "simpatico", "solicitous", "somnolent", "sonorous",
    "sophistry", "soporific", "specious", "spurious", "stolid",
    "stringent", "stupefy", "subjugate", "sublimate", "subterfuge",
    "succinct", "supercilious", "supplant", "surreptitious", "sycophant",
    "taciturn", "tangential", "temerity", "tempestuous", "tenacious",
    "tendentious", "terse", "torpid", "tractable", "transgression",
    "transient", "tremulous", "truculent", "turgid", "ubiquitous",
    "umbrage", "unctuous", "unequivocal", "unflagging", "untenable",
    "urbane", "vacillate", "vacuous", "vainglorious", "variegated",
    "vehement", "venal", "venerable", "veracious", "verbose",
    "vestige", "vicissitude", "vindicate", "virtuoso", "vitriolic",
    "vituperate", "vociferous", "voluble", "voracious", "wanton",
    "zealous",
]


class DictionaryConnector(Connector):
    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(config)
        transport = config.get("transport")
        self._client = httpx.AsyncClient(
            transport=transport,
            headers={"User-Agent": "KhalkedonHerald/1.0 (daily newspaper; https://github.com/khalkedon/herald)"},
            timeout=10.0,
        )

    async def fetch(self, **params: Any) -> ConnectorResult:
        day_of_year = params.get("day_of_year", 0)
        word = WORDS[day_of_year % len(WORDS)]

        try:
            resp = await self._client.get(f"{BASE_URL}/{word}")
            resp.raise_for_status()
            entries = resp.json()
            entry = entries[0]
            meaning = entry["meanings"][0]
            defn = meaning["definitions"][0]

            data = {
                "word": word,
                "phonetic": entry.get("phonetic"),
                "part_of_speech": meaning["partOfSpeech"],
                "definition": defn["definition"],
                "example": defn.get("example"),
            }
        except Exception:
            data = {
                "word": word,
                "phonetic": None,
                "part_of_speech": "unknown",
                "definition": "A word worthy of further inquiry.",
                "example": None,
            }

        return ConnectorResult(
            connector_name="dictionary",
            fetched_at=datetime.now(timezone.utc),
            data=data,
        )

    async def close(self) -> None:
        await self._client.aclose()
