from pathlib import Path
import re


def _constitution_rule(number: int) -> str:
    """Read one numbered rule and normalize Markdown and whitespace."""
    path = Path(__file__).resolve().parents[1] / "docs" / "constitution.md"
    content = path.read_text(encoding="utf-8")
    rules = re.split(r"(?m)^\s*(\d+)\.\s+", content)
    bodies = [
        body for index, body in zip(rules[1::2], rules[2::2])
        if index == str(number)
    ]
    assert len(bodies) == 1, f"Rule {number} must appear exactly once"
    return " ".join(bodies[0].replace("**", "").replace("`", "").split()).casefold()


def test_constitution_rule_4_allows_controller_and_mock_tests():
    """
    Verifica que la Regla 4 de docs/constitution.md haya sido formalmente enmendada
    para autorizar pruebas unitarias del controlador y contratos de presentación
    utilizando vistas simuladas en memoria (mocks/fakes con biblioteca estándar).
    """
    constitution_path = Path(__file__).resolve().parent.parent / "docs" / "constitution.md"
    assert constitution_path.exists(), "docs/constitution.md debe existir"
    
    content = constitution_path.read_text(encoding="utf-8").lower()
    
    # Debe contemplar tanto módulos puros como controlador y vistas simuladas/mocks
    assert "controlador" in content, "La constitución debe autorizar pruebas sobre el controlador"
    assert "mocks" in content or "fakes" in content, "La constitución debe autorizar vistas simuladas/mocks"
    assert "dependencias" in content, "Debe preservar la regla de cero dependencias externas"


def test_constitution_rule_1_authorizes_flet_gui_dependency():
    """
    Verifica que la Regla 1 de docs/constitution.md haya sido formalmente enmendada
    para autorizar flet como dependencia exclusiva de la capa de presentación gráfica.
    """
    constitution_path = Path(__file__).resolve().parent.parent / "docs" / "constitution.md"
    assert constitution_path.exists(), "docs/constitution.md debe existir"

    content = constitution_path.read_text(encoding="utf-8").lower()
    assert "flet" in content, "La constitución debe autorizar formalmente la dependencia flet para la capa gráfica"

    # Verificar requirements.txt
    req_path = Path(__file__).resolve().parent.parent / "requirements.txt"
    assert req_path.exists(), "requirements.txt debe existir"
    req_content = req_path.read_text(encoding="utf-8").lower()
    assert "flet" in req_content, "requirements.txt debe contener flet"

    # Verificar justificación en MEMORY.md
    memory_path = Path(__file__).resolve().parent.parent / "MEMORY.md"
    assert memory_path.exists(), "MEMORY.md debe existir"
    mem_content = memory_path.read_text(encoding="utf-8").lower()
    assert "flet" in mem_content, "MEMORY.md debe justificar el uso de flet"


def test_constitution_rule_5_authorizes_settings_json():
    """
    Verifica que la Regla 5 de docs/constitution.md haya sido enmendada
    para autorizar formalmente el archivo local de configuración de usuario settings.json.
    """
    rule = _constitution_rule(5)
    _, _, policy = rule.partition(". ")
    assert policy == (
        "coda solo escribe dentro de downloads/, app.log y el archivo local de "
        "configuración settings.json. nunca modifica, lee ni elimina archivos "
        "fuera de esas rutas."
    ), "Rule 5 must preserve the closed list of authorized paths"

    import config
    assert hasattr(config, "SETTINGS_FILE"), "config debe definir SETTINGS_FILE"
    assert config.SETTINGS_FILE.name == "settings.json", "SETTINGS_FILE debe llamarse settings.json"
    assert hasattr(config, "DEFAULT_THEME"), "config debe definir DEFAULT_THEME"
    assert config.DEFAULT_THEME == "dark", "DEFAULT_THEME debe ser 'dark'"
    assert hasattr(config, "DEFAULT_LANGUAGE"), "config debe definir DEFAULT_LANGUAGE"
    assert config.DEFAULT_LANGUAGE == "es", "DEFAULT_LANGUAGE debe ser 'es'"
    assert hasattr(config, "SUPPORTED_THEMES"), "config debe definir SUPPORTED_THEMES"
    assert hasattr(config, "SUPPORTED_LANGUAGES"), "config debe definir SUPPORTED_LANGUAGES"


def test_constitution_rule_6_authorizes_i18n():
    """
    Verifica que la Regla 6 de docs/constitution.md haya sido enmendada
    para autorizar la internacionalización (i18n) y soporte en inglés a elección del usuario.
    """
    rule = _constitution_rule(6)
    assert (
        "mensajes, menús y errores en pantalla van en español por defecto, "
        "autorizando la internacionalización (i18n) a idioma inglés a elección "
        "explícita del usuario mediante la configuración."
    ) in rule, "Rule 6 must retain Spanish by default and require explicit opt-in to English"
    assert "nombres de funciones, variables y logs técnicos van estrictamente en inglés." in rule

    memory_path = Path(__file__).resolve().parent.parent / "MEMORY.md"
    mem_content = memory_path.read_text(encoding="utf-8").lower()
    assert "settings.json" in mem_content, "MEMORY.md debe documentar la justificación de settings.json"
    assert "i18n" in mem_content or "internacionalización" in mem_content, "MEMORY.md debe documentar la justificación de internacionalización"
