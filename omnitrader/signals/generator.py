"""Signal generation from shared indicator DataFrames."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping, Optional, Tuple

import pandas as pd

from omnitrader.core.types import Direction

from .definitions import SignalDefinition, default_signal_definitions


@dataclass(frozen=True)
class SignalEvent:
    """One active signal at a specific bar."""

    name: str
    direction: Direction
    timestamp: object
    strength: float = 1.0


class SignalGenerator:
    """Apply reusable signal definitions without mutating indicator data."""

    def __init__(self, definitions: Optional[Iterable[SignalDefinition]] = None):
        selected = tuple(definitions) if definitions is not None else default_signal_definitions()
        names = [definition.name for definition in selected]
        if len(names) != len(set(names)):
            raise ValueError("Signal definition names must be unique")
        self.definitions: Tuple[SignalDefinition, ...] = selected

    @property
    def definitions_by_name(self) -> Mapping[str, SignalDefinition]:
        """Expose definitions for registries and strategy introspection."""
        return {definition.name: definition for definition in self.definitions}

    def generate(self, indicators: pd.DataFrame) -> pd.DataFrame:
        """Return a copy of ``indicators`` enriched with boolean signal columns."""
        if not isinstance(indicators, pd.DataFrame):
            raise TypeError("indicators must be a pandas DataFrame")
        if indicators.empty:
            return indicators.copy()
        if not indicators.index.is_monotonic_increasing:
            raise ValueError("indicators must be ordered chronologically")

        generated = indicators.copy()
        for definition in self.definitions:
            generated[definition.name] = definition.evaluate(indicators)
        return generated

    def latest_events(self, signals: pd.DataFrame) -> Tuple[SignalEvent, ...]:
        """Return active signals on the final available bar only."""
        if not isinstance(signals, pd.DataFrame):
            raise TypeError("signals must be a pandas DataFrame")
        if signals.empty:
            return ()
        if not signals.index.is_monotonic_increasing:
            raise ValueError("signals must be ordered chronologically")

        last = signals.iloc[-1]
        timestamp = signals.index[-1]
        events = []
        for definition in self.definitions:
            if bool(last.get(definition.name, False)):
                events.append(
                    SignalEvent(
                        name=definition.name,
                        direction=definition.direction,
                        timestamp=timestamp,
                    )
                )
        return tuple(events)

    def active_names(self, signals: pd.DataFrame) -> Tuple[str, ...]:
        """Return active signal names on the final bar."""
        return tuple(event.name for event in self.latest_events(signals))
