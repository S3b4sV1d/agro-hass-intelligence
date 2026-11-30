

def test_precargar_no_falla_sin_indice_ni_en_demo(monkeypatch, tmp_path) -> None:
    from src.rag import config, retriever

    monkeypatch.setattr(config, "RAG_MODO", "demo")
    assert retriever.precargar() is False
    monkeypatch.setattr(config, "RAG_MODO", "auto")
    monkeypatch.setattr(config, "INDICE_DIR", tmp_path / "sin_indice")
    assert retriever.precargar() is False
