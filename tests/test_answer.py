from ragdoc.answer import AnthropicLLM, answer_question, best_snippet
from ragdoc.textutils import tokens


def test_best_snippet_keeps_whole_procedure():
    text = "Conduite à tenir :\n1. Un.\n2. Deux.\n3. Trois.\n4. Quatre."
    assert best_snippet(text, tokens("que faire")).count("\n") == 4


def test_best_snippet_picks_the_sentence_that_answers():
    text = "La pompe est ancienne. Le débit nominal est de 12 m3/h. Elle est dans le local."
    assert best_snippet(text, tokens("quel est le débit nominal ?")) == "Le débit nominal est de 12 m3/h."


def test_statuses(index):
    ok = answer_question(index, "Quelle est la pression normale du circuit de chauffage ?")
    assert ok.status == "trouvee" and ok.sources and ok.mode == "extraits"
    none = answer_question(index, "Quel est le menu de la cantine cette semaine ?")
    assert none.status == "aucune" and none.abstained and none.sources == []


def test_one_word_question_is_never_presented_as_sure(index):
    # « son » ne renvoie à rien (pas de mémoire de conversation) : il ne reste que « numéro »,
    # présent dans la page d'astreinte, ce qui donnait 100 % de confiance.
    ans = answer_question(index, "quel est son numero")
    assert ans.status != "trouvee" and ans.confidence < 0.5


def test_sources_are_grouped_by_section_and_tables_are_complete(index):
    ans = answer_question(index, "Quels champs sont obligatoires pour saisir une intervention dans la GMAO ?")
    sections = [(s.doc, s.section) for s in ans.sources]
    assert len(sections) == len(set(sections))  # pas de doublon de section
    assert "Temps passé" in ans.text and "Pièces utilisées" in ans.text


class FakeClient:
    """Faux client Anthropic : permet de tester le mode LLM sans réseau ni clé."""

    def __init__(self, fail=False):
        self.fail, self.calls = fail, []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.fail:
            raise RuntimeError("panne réseau")
        block = type("Block", (), {"type": "text", "text": "Entre 1,5 et 2,0 bar [1]."})()
        return type("Response", (), {"content": [block]})()


def test_llm_mode_receives_numbered_excerpts_and_grounding_rules(index):
    client = FakeClient()
    ans = answer_question(index, "Quelle est la pression normale du circuit de chauffage ?",
                          llm=AnthropicLLM(client=client, model="modele-test"))
    assert ans.mode == "llm" and ans.text == "Entre 1,5 et 2,0 bar [1]."
    call = client.calls[0]
    assert call["model"] == "modele-test"
    assert "UNIQUEMENT à partir des extraits" in call["system"]
    assert "[1]" in call["messages"][0]["content"] and "<extraits>" in call["messages"][0]["content"]


def test_llm_failure_falls_back_to_extracts(index):
    ans = answer_question(index, "Quelle est la pression normale du circuit de chauffage ?",
                          llm=AnthropicLLM(client=FakeClient(fail=True)))
    assert ans.mode == "extraits" and ans.sources


def test_llm_is_not_called_when_nothing_relevant(index):
    client = FakeClient()
    answer_question(index, "Quel est le menu de la cantine cette semaine ?", llm=AnthropicLLM(client=client))
    assert client.calls == []
