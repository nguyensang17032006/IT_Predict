from abc import ABC, abstractmethod
from typing import List, Tuple
from pathlib import Path
from .entities import JobRaw, JobClean


class IFileStorage(ABC):
    """Interface đọc thông tin và parse dữ liệu file cục bộ CSV."""

    @abstractmethod
    def parse_raw_csv(self, file_path: Path, source_name: str) -> List[JobRaw]:
        pass

    @abstractmethod
    def parse_clean_csv(self, file_path: Path) -> List[JobClean]:
        pass

    @abstractmethod
    def get_file_metadata(self, file_path: Path) -> Tuple[bool, str, int, str]:
        """Trả về (exists, formatted_size, record_count, last_modified)"""
        pass
