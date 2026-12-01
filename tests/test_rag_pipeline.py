"""Pruebas del pipeline RAG: limpieza, chunking, IDs estables y lógica de umbral (sin modelos)."""

from pathlib import Path

import pytest

from src.rag import config, ingesta, retriever
from src.rag.busqueda import Resultado
from src.rag.ingesta import Fragmento, es_tabla_de_contenido, limpiar_texto, segmentar
from src.rag.seleccion_modelo import auc, mejor_umbral
from src.schemas import ConsultaRAG


def test_limpieza_une_guiones_y_quita_encabezados() -> None:
    crudo = "DIRECCIÓN DE SANIDAD Página: 3 de 9\nla inspec-\nción de frutos­   en campo"
    repetidas = {ingesta._normalizar_linea("DIRECCIÓN DE SANIDAD Página: 7 de 9")}
    assert limpiar_texto(crudo, repetidas) == "la inspección de frutos en campo"


def test_segmentar_respeta_tamano_y_solape() -> None:
    texto = " ".join(f"palabra{i}" for i in range(600))
    piezas = segmentar(texto, tam=200, solape=50)
    assert len(piezas) > 1
    assert all(0 < len(p) <= 200 for p in piezas)
    assert piezas[0].split()[-1] in piezas[1]  # hay solape entre ventanas consecutivas
    assert piezas[-1].endswith("palabra599")


def test_tabla_de_contenido_detectada() -> None:
    toc = "1. Riego ........ 3 2. Poda ........ 5 3. Plagas ....... 7 4. Cosecha ....... 9"
    assert es_tabla_de_contenido(toc)
    assert not es_tabla_de_contenido("El riego por pulsos mejora la aireación del suelo.")


def _corpus_local_completo() -> bool:
    from src.rag.descargar_corpus import cargar_manifiesto

    return all((config.CORPUS_DIR / d.archivo).exists() for d in cargar_manifiesto())


@pytest.mark.skipif(not _corpus_local_completo(), reason="corpus no descargado")
def test_ids_estables_unicos_y_sin_duplicados() -> None:
    manifiesto = config.CORPUS_DIR / "manifest.json"
    a = ingesta.fragmentar_corpus(config.CORPUS_DIR, manifiesto)
    b = ingesta.fragmentar_corpus(config.CORPUS_DIR, manifiesto)
    assert [f.chunk_id for f in a] == [f.chunk_id for f in b]
    assert len({f.chunk_id for f in a}) == len(a)
    assert len({(f.doc_id, f.sha1_texto) for f in a}) == len(a)
    assert all(f.pagina >= 1 for f in a)


def _frag(pagina: int, texto: str = "texto del manual") -> Fragmento:
    return Fragmento(f"doc:p{pagina:03d}:c00", "doc", "doc.pdf", "Título", "INIA", "2020",
                     pagina, texto, "sha")


class _IndiceFalso:
    def __init__(self, scores: list[float], rerank: list[float] | None = None) -> None:
        self.scores = scores
        self.rerank = rerank

    def buscar(self, consulta: str, k: int, rerank: bool = False) -> list[Resultado]:
        rr = self.rerank if rerank else [None] * len(self.scores)
        return [Resultado(_frag(i + 1), s, r) for i, (s, r) in enumerate(zip(self.scores, rr))][:k]


@pytest.fixture
def indice_falso(monkeypatch: pytest.MonkeyPatch):
    def _instalar(scores: list[float], rerank: list[float] | None = None) -> None:
        import src.rag.busqueda as busqueda

        monkeypatch.setattr(config, "RAG_MODO", "indice")
        monkeypatch.setattr(config, "RAG_UMBRAL", 0.80)
        monkeypatch.setattr(config, "RAG_UMBRAL_RERANK", 0.0)
        monkeypatch.setattr(config, "RAG_RERANK", rerank is not None)
        monkeypatch.setattr(retriever, "indice_disponible", lambda: True)
        monkeypatch.setattr(busqueda, "cargar_indice", lambda carpeta: _IndiceFalso(scores, rerank))

    return _instalar


def test_con_rerank_el_umbral_usa_el_logit_del_cross_encoder(indice_falso) -> None:
    indice_falso([0.95, 0.90], rerank=[-1.2, -3.0])  # coseno alto pero el reranker lo rechaza
    assert retriever.consultar_manual_agronomico("receta de guacamole")["hay_respaldo"] is False
    indice_falso([0.84, 0.83], rerank=[2.5, -0.5])
    salida = retriever.consultar_manual_agronomico("monitoreo de plagas")
    assert salida["hay_respaldo"] is True
    assert [f["score_rerank"] for f in salida["fragmentos"]] == [2.5]


def test_bajo_umbral_declara_sin_respaldo(indice_falso) -> None:
    indice_falso([0.79, 0.75])
    salida = retriever.consultar_manual_agronomico("¿precio del dólar?")
    assert salida["hay_respaldo"] is False and salida["fragmentos"] == []
    assert "umbral" in salida["motivo"]


def test_sobre_umbral_devuelve_solo_fragmentos_que_lo_superan(indice_falso) -> None:
    indice_falso([0.86, 0.81, 0.70])
    salida = retriever.consultar_manual_agronomico("inspección de frutos", top_k=3)
    validado = ConsultaRAG(**salida)
    assert validado.hay_respaldo is True
    assert [f.pagina for f in validado.fragmentos] == [1, 2]
    assert salida["fragmentos"][0]["chunk_id"] == "doc:p001:c00"
    assert salida["modo"] == retriever.MODO_INDICE


def test_metricas_de_calibracion() -> None:
    assert auc([0.9, 0.8], [0.5, 0.6]) == 1.0
    assert auc([0.5], [0.5]) == 0.5
    umbral, ba = mejor_umbral([0.85, 0.9], [0.7, 0.75])
    assert 0.75 < umbral <= 0.85 and ba == 1.0
