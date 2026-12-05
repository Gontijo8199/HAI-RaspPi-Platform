"""Regra do Peixe ou Lixo: gerador, rótulos e KNN, sem Qt."""

import pytest

from modules.peixe_lixo.logic import FISH, TRASH, FishTrashSession, build_datasets


def label(session, count, *, invert=False):
    for _ in range(count):
        item = session.current_item()
        assert item is not None
        choice = item.true_label
        if invert:
            choice = TRASH if choice == FISH else FISH
        session.label_current(choice)


def test_gerador_e_deterministico_e_balanceado():
    train_a, test_a = build_datasets()
    train_b, test_b = build_datasets()
    assert len(train_a) >= 36
    assert len(test_a) == 12
    assert [item.features for item in train_a] == [item.features for item in train_b]
    assert [item.kind for item in test_a] == [item.kind for item in test_b]
    assert sum(item.true_label == FISH for item in test_a) == 6
    assert sum(item.true_label == TRASH for item in test_a) == 6
    assert len({item.kind for item in train_a if item.true_label == FISH}) == 3
    assert len({item.kind for item in train_a if item.true_label == TRASH}) == 6


def test_current_item_avanca_ao_rotular():
    session = FishTrashSession()
    first = session.current_item()
    assert first is not None and session.has_item
    session.label_current(FISH)
    assert session.labeled_count == 1
    assert session.fish_count == 1 and session.trash_count == 0
    assert session.current_item() is not first


def test_nao_treina_sem_as_duas_classes():
    session = FishTrashSession()
    session.label_current(FISH)
    ready, hint = session.can_train()
    assert not ready and "pelo menos" in hint
    with pytest.raises(ValueError):
        session.train_and_evaluate()


def test_rotulo_invalido_e_recusado():
    session = FishTrashSession()
    with pytest.raises(ValueError):
        session.label_current("plastico")


def test_mais_dados_corretos_melhoram_a_acuracia():
    few = FishTrashSession()
    label(few, 2)
    report_few = few.train_and_evaluate()

    many = FishTrashSession()
    label(many, 14)
    report_many = many.train_and_evaluate()

    assert report_many.total_count == 12
    assert report_many.accuracy >= 0.85
    assert report_many.accuracy > report_few.accuracy
    assert not report_many.inverted_labels


def test_rotulos_invertidos_derrubam_a_acuracia():
    session = FishTrashSession()
    label(session, 14, invert=True)
    report = session.train_and_evaluate()
    assert report.accuracy <= 0.20
    assert report.inverted_labels
    assert "ao contrário" in report.insight
    assert sum(not prediction.correct for prediction in report.predictions) >= 10


def test_confianca_sobe_com_mais_exemplos():
    def mean_confidence(report):
        return sum(prediction.confidence for prediction in report.predictions) / report.total_count

    few = FishTrashSession()
    label(few, 2)
    report_few = few.train_and_evaluate()

    many = FishTrashSession()
    label(many, 14)
    report_many = many.train_and_evaluate()

    assert mean_confidence(report_few) < 0.85
    assert mean_confidence(report_many) > mean_confidence(report_few)
    assert max(prediction.confidence for prediction in report_many.predictions) < 1.0


def test_classificar_mais_acumula_os_exemplos():
    session = FishTrashSession()
    label(session, 14)
    first = session.train_and_evaluate()
    assert session.labeled_count == 14

    label(session, 2)
    second = session.train_and_evaluate()

    assert session.labeled_count == 16
    assert session.fish_count + session.trash_count == 16
    assert second.total_count == first.total_count == 12
    assert second.accuracy >= first.accuracy


def test_reset_limpa_rotulos_e_volta_ao_primeiro_item():
    session = FishTrashSession()
    label(session, 4)
    session.train_and_evaluate()
    session.reset()
    assert session.labeled_count == 0
    assert not session.can_train()[0]
    assert session.current_item().item_id == 1
