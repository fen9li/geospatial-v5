from abc import ABC, abstractmethod
from typing import Any, Type
from pydantic import BaseModel

class Tool(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """Name of the tool."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Description of what the tool does."""
        pass

    @property
    def args_schema(self) -> Type[BaseModel] | None:
        """Pydantic schema for the tool's inputs."""
        return None

    @abstractmethod
    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Execute the tool's core logic."""
        pass
