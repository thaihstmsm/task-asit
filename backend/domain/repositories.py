from __future__ import annotations

from typing import Protocol, Optional, List, Dict


class LeaveTypeRepository(Protocol):
    def get_all(self) -> List[Dict]:
        ...

    def get_by_code(self, code: str) -> Optional[Dict]:
        ...


class VehicleRepository(Protocol):
    def get_all(self) -> List[Dict]:
        ...


