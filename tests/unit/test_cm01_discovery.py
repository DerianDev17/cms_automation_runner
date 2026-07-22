from pages.cm01_page import CM01Page


class ProbeCM01Page(CM01Page):
    def __init__(self):
        super().__init__(page=None)
        self.calls = []
        self.current_candidate_is_valid = False

    def open(self):
        self.calls.append(("open",))

    def select_buscar_por(self, label="Consulta Por Nombre"):
        self.calls.append(("select_buscar_por", label))

    def consultar_por_nombre(self, apellidos, nombres):
        self.calls.append(("consultar_por_nombre", apellidos, nombres))
        self.current_candidate_is_valid = apellidos == "pedro" and nombres == "pedro"

    def seleccionar_y_continuar_hasta_generales(self, max_filas=None):
        self.calls.append(("seleccionar_y_continuar_hasta_generales", max_filas))
        return self.current_candidate_is_valid

    def capture_evidencia(self, label="solicitud"):
        self.calls.append(("capture_evidencia", label))
        return f"{label}.png"


def test_run_discovery_tries_candidates_until_generales_without_requesting_card():
    page = ProbeCM01Page()

    result = page.run_discovery(["sinmatch,uno", "pedro,pedro"])

    assert result["success"] is True
    assert result["mode"] == "discovery"
    assert result["candidate"] == {"apellidos": "pedro", "nombres": "pedro"}
    assert result["evidence"] == "generales.png"
    assert result["attempts"] == [
        {"candidate": {"apellidos": "sinmatch", "nombres": "uno"}, "success": False},
        {"candidate": {"apellidos": "pedro", "nombres": "pedro"}, "success": True},
    ]
    assert ("consultar_por_nombre", "sinmatch", "uno") in page.calls
    assert ("consultar_por_nombre", "pedro", "pedro") in page.calls
    assert not any(call[0] == "solicitar" for call in page.calls)


def test_parse_candidate_accepts_pipe_separator_for_runtime_env_values():
    assert CM01Page._parse_candidate("pedro|pedro") == {
        "apellidos": "pedro",
        "nombres": "pedro",
    }
