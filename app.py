#!/usr/bin/env python3
from __future__ import annotations
import sys
import types
from typing import Any

# backend modüllerini import ediyoruz
import backend.constants
import backend.utils
import backend.config
import backend.metrics.cpu
import backend.metrics.memory
import backend.metrics.disk
import backend.metrics.network
import backend.metrics.gpu
import backend.metrics.host
import backend.automation
import backend.server

# IDE'ler ve statik analiz araçlarının sembolleri görebilmesi için doğrudan importlar:
from backend.constants import *
from backend.utils import *
from backend.config import *
from backend.metrics.cpu import *
from backend.metrics.memory import *
from backend.metrics.disk import *
from backend.metrics.network import *
from backend.metrics.gpu import *
from backend.metrics.host import *
from backend.automation import *
from backend.server import *

# Modül düzeyinde proxy (sys.modules re-binding) sınıfı.
# Bu sınıf sayesinde test paketinin global değişken re-assignment (atama) işlemleri backend modüllerine yansıtılır.
class FacadeModule(types.ModuleType):
    def __init__(self, original_module):
        super().__init__(original_module.__name__)
        self.__doc__ = original_module.__doc__
        self.__file__ = original_module.__file__
        self.__package__ = original_module.__package__
        self.__path__ = getattr(original_module, '__path__', None)

    def __getattr__(self, name: str) -> Any:
        # Öncelikle backend modüllerindeki sembolleri sırayla arayalım
        for mod in (
            backend.constants,
            backend.utils,
            backend.config,
            backend.metrics.cpu,
            backend.metrics.memory,
            backend.metrics.disk,
            backend.metrics.network,
            backend.metrics.gpu,
            backend.metrics.host,
            backend.automation,
            backend.server,
        ):
            if hasattr(mod, name):
                return getattr(mod, name)
        raise AttributeError(f"module '{__name__}' has no attribute '{name}'")

    def __setattr__(self, name: str, value: Any) -> None:
        # Özel proxy atamaları (sabitler ve cache'ler):
        if name == "_ping_cache":
            backend.metrics.network._ping_cache = value
            super().__setattr__(name, value)
            return
        if name == "_host_overview_cache":
            backend.metrics.host._host_overview_cache = value
            super().__setattr__(name, value)
            return

        if name in ("CONFIG_DIR", "DATA_DIR", "CONFIG_PATH", "AUDIT_LOG_PATH"):
            setattr(backend.constants, name, value)
            for mod_name in ("config", "automation", "server", "utils"):
                mod = sys.modules.get(f"backend.{mod_name}")
                if mod and hasattr(mod, name):
                    setattr(mod, name, value)
            super().__setattr__(name, value)
            return

        # Genel Yamalama (Monkeypatching) Desteği:
        # Eğer testler app.run_command_helper = mock_func gibi bir atama yapıyorsa,
        # bu sembolün tanımlı (import edilmiş veya oluşturulmuş) olduğu tüm backend modüllerindeki değerleri de güncelleyelim.
        for mod in (
            backend.constants,
            backend.utils,
            backend.config,
            backend.metrics.cpu,
            backend.metrics.memory,
            backend.metrics.disk,
            backend.metrics.network,
            backend.metrics.gpu,
            backend.metrics.host,
            backend.automation,
            backend.server,
        ):
            if name in mod.__dict__:
                setattr(mod, name, value)

        # Standart attribute atama işlemini de yapalım ki facade üzerinden okumalarda da güncel değer dönsün
        super().__setattr__(name, value)

# Modül düzeyindeki proxy sınıfını etkinleştiriyoruz:
sys.modules[__name__] = FacadeModule(sys.modules[__name__])

if __name__ == "__main__":
    import sys as _sys
    # main backend/server.py içinden geliyor.
    _sys.exit(main())
