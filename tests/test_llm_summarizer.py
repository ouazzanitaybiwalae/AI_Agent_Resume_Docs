import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import llm_summarizer as ls


class FakeClient:
    """Faux client Groq : enregistre les prompts, ne fait aucun appel réseau."""

    def __init__(self, fail_with=None):
        self.prompts = []
        self.fail_with = fail_with
        self.chat = self
        self.completions = self

    def create(self, model, messages, **kwargs):
        self.kwargs = kwargs
        self.model = model
        if self.fail_with:
            raise self.fail_with
        self.prompts.append(messages[-1]["content"])
        n = len(self.prompts)

        class Msg:
            content = "" if getattr(self, "empty", False) else f"NOTE-{n}"

        class Choice:
            message = Msg()

        class Resp:
            choices = [Choice()]

        return Resp()


def chunker_3(_text):
    return ["partie A", "partie B", "partie C"]


def test_consignes_dans_les_prompts():
    client = FakeClient()
    ls.summarize_with_llm("x", "cours", "résumé hiérarchique avec définitions",
                          client=client, chunker=chunker_3, verbose=False)
    assert all("résumé hiérarchique avec définitions" in p for p in client.prompts)


def test_map_reduce_nombre_d_appels():
    client = FakeClient()
    result = ls.summarize_with_llm("x", "cours", "", client=client, chunker=chunker_3, verbose=False)
    assert len(client.prompts) == 4          # 3 parties + 1 fusion finale
    assert result == "NOTE-4"
    assert "NOTE-1" in client.prompts[-1]    # la fusion reçoit les notes


def test_petit_document_un_seul_appel():
    client = FakeClient()
    ls.summarize_with_llm("x", "general", "", client=client,
                          chunker=lambda t: ["texte court"], verbose=False)
    assert len(client.prompts) == 1


def test_sans_cle_pas_de_llm(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert ls.try_llm_summary("texte") is None


def test_repli_si_erreur_non_retentable(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "fake")
    monkeypatch.setenv("USE_LLM_SUMMARY", "1")
    monkeypatch.setattr(ls, "_get_client", lambda: FakeClient(fail_with=ValueError("clé invalide")))
    monkeypatch.setattr(ls, "chunk_text_by_paragraphs", chunker_3)
    assert ls.try_llm_summary("texte") is None


def test_summarize_text_extractif_si_llm_desactive(monkeypatch):
    monkeypatch.setenv("USE_LLM_SUMMARY", "0")
    from summarizer import summarize_text
    out = summarize_text("L'IA transforme le monde. " * 40, doc_type="general", instructions="")
    assert isinstance(out, str) and out.strip()


def test_summarize_text_prefere_le_resume_llm(monkeypatch):
    import summarizer
    monkeypatch.setattr(summarizer, "try_llm_summary",
                        lambda text, doc_type, instructions, info=None: "## Grands axes\n1. MLOps")
    out = summarizer.summarize_text("Un texte quelconque. " * 30, doc_type="cours",
                                    instructions="résumé hiérarchique")
    assert out.startswith("## Grands axes")


def test_api_renvoie_la_methode_et_le_statut(monkeypatch):
    monkeypatch.setenv("USE_LLM_SUMMARY", "0")
    from fastapi.testclient import TestClient
    from api.main import app
    r = TestClient(app).post(
        "/summarize",
        files={"file": ("cours.txt", ("Le MLOps combine ML et DevOps. " * 60).encode("utf-8"), "text/plain")},
        data={"doc_type": "auto", "instructions": ""},
    )
    body = r.json()
    assert body["method"] == "extractif"
    assert "GROQ_API_KEY" in body["llm_status"]


def test_gpt_oss_recoit_reasoning_effort_low():
    client = FakeClient()
    ls.summarize_with_llm("x", "cours", "", client=client,
                          chunker=lambda t: ["texte court"], verbose=False)
    assert client.model.startswith("openai/gpt-oss")
    assert client.kwargs["reasoning_effort"] == "low"
    assert "max_completion_tokens" in client.kwargs


def test_reponse_vide_declenche_une_erreur():
    client = FakeClient()
    client.empty = True
    with pytest.raises(RuntimeError):
        ls.summarize_with_llm("x", "cours", "", client=client,
                              chunker=lambda t: ["texte court"], verbose=False)
