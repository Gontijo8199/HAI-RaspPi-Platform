"""Regra do Peixe ou Lixo: banco separado, rótulos e regressão logística, sem Qt."""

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


def mean_confidence(report):
    return sum(prediction.confidence for prediction in report.predictions) / report.total_count


def test_gerador_tem_banco_grande_e_separado():
    train_a, test_a = build_datasets()
    train_b, test_b = build_datasets()
    assert len(train_a) >= 36
    assert len(test_a) == 16
    assert [item.features for item in train_a] == [item.features for item in train_b]
    assert [item.kind for item in test_a] == [item.kind for item in test_b]
    assert sum(item.true_label == FISH for item in test_a) == 8
    assert sum(item.true_label == TRASH for item in test_a) == 8
    train_ids = {item.item_id for item in train_a}
    test_ids = {item.item_id for item in test_a}
    assert train_ids.isdisjoint(test_ids)
    assert len(train_ids) == len(train_a)
    assert len(train_ids | test_ids) >= 36


def test_fila_de_treino_vem_em_rajadas_equilibradas():
    train, _ = build_datasets()
    labels = [item.true_label for item in train]
    runs = []
    current = 1
    for previous, following in zip(labels, labels[1:]):
        if previous == following:
            current += 1
        else:
            runs.append(current)
            current = 1
    runs.append(current)
    assert max(runs) >= 2
    assert any(run >= 2 for run in runs)
    assert any(labels[index] != labels[index + 1] for index in range(len(labels) - 1))
    fish_share = labels.count(FISH) / len(labels)
    assert 0.4 <= fish_share <= 0.6
    assert labels.count(FISH) > 0 and labels.count(TRASH) > 0


def test_figuras_tem_variedade_e_cores_compartilhadas():
    train, _ = build_datasets()
    fish = [item for item in train if item.true_label == FISH]
    trash = [item for item in train if item.true_label == TRASH]
    assert len({item.kind for item in fish}) >= 3
    assert len({item.kind for item in trash}) >= 7
    assert len({item.color for item in fish} & {item.color for item in trash}) >= 5
    assert len({item.scale for item in fish}) > 1
    assert len({item.scale for item in trash}) > 1
    assert {item.stripes for item in fish} == {True, False}
    assert any(item.fin for item in fish)
    assert any(not item.eye for item in fish) and any(not item.tail for item in fish)
    assert any(item.eye for item in trash) and any(item.tail for item in trash)
    assert any(item.fin for item in trash)


def test_current_item_avanca_ao_rotular():
    session = FishTrashSession()
    first = session.current_item()
    assert first is not None and session.has_item
    session.label_current(FISH)
    assert session.labeled_count == 1
    assert session.fish_count == 1 and session.trash_count == 0
    assert session.current_item() is not first


def test_fila_mostra_os_proximos_itens():
    session = FishTrashSession()
    queue = session.upcoming_items(4)
    assert len(queue) == 4
    assert all(item.item_id != session.current_item().item_id for item in queue)
    session.label_current(FISH)
    assert session.upcoming_items(4)[0].item_id == 3


def test_nao_treina_sem_as_duas_classes():
    session = FishTrashSession()
    session.label_current(FISH)
    ready, hint = session.can_train()
    assert not ready and "pelo menos" in hint
    with pytest.raises(ValueError):
        session.train_and_evaluate()


def test_um_de_cada_libera_mas_avisa_que_e_pouco():
    session = FishTrashSession()
    session.label_current(FISH)
    session.label_current(TRASH)
    ready, hint = session.can_train()
    assert ready
    assert "Poucos" in hint


def test_dois_de_cada_ja_ficam_prontos():
    session = FishTrashSession()
    label(session, 8)
    assert session.fish_count >= 2 and session.trash_count >= 2
    ready, hint = session.can_train()
    assert ready
    assert "Pronto" in hint


def test_rotulo_invalido_e_recusado():
    session = FishTrashSession()
    with pytest.raises(ValueError):
        session.label_current("plastico")


@pytest.mark.parametrize("count", (6, 10))
def test_poucos_exemplos_ficam_entre_45_e_72_por_cento(count):
    session = FishTrashSession()
    label(session, count)
    if count == 10:
        assert session.fish_count == session.trash_count == 5
    report = session.train_and_evaluate()
    assert report.total_count == 16
    assert 0.45 <= report.accuracy <= 0.72
    assert not report.inverted_labels


@pytest.mark.parametrize("count", (20, 30, 40))
def test_muitos_exemplos_sobem_para_80_por_cento_ou_mais(count):
    session = FishTrashSession()
    label(session, count)
    if count == 30:
        assert session.fish_count == session.trash_count == 15
    report = session.train_and_evaluate()
    assert report.accuracy >= 0.8
    assert not report.inverted_labels


def test_mais_dados_corretos_melhoram_a_acuracia():
    few = FishTrashSession()
    label(few, 6)
    report_few = few.train_and_evaluate()

    many = FishTrashSession()
    label(many, 20)
    report_many = many.train_and_evaluate()

    assert report_many.accuracy > report_few.accuracy
    assert report_many.accuracy - report_few.accuracy >= 0.15


def test_rotulos_invertidos_derrubam_a_acuracia():
    session = FishTrashSession()
    label(session, 30, invert=True)
    report = session.train_and_evaluate()
    assert report.accuracy <= 0.20
    assert report.inverted_labels
    assert "ao contrário" in report.insight
    assert sum(not prediction.correct for prediction in report.predictions) >= 14


def test_confianca_sobe_com_mais_exemplos():
    few = FishTrashSession()
    label(few, 6)
    report_few = few.train_and_evaluate()

    many = FishTrashSession()
    label(many, 20)
    report_many = many.train_and_evaluate()

    assert mean_confidence(report_few) < 0.85
    assert mean_confidence(report_many) > mean_confidence(report_few)
    assert max(prediction.confidence for prediction in report_many.predictions) < 1.0


def test_classificar_mais_acumula_os_exemplos():
    session = FishTrashSession()
    label(session, 20)
    first = session.train_and_evaluate()
    assert session.labeled_count == 20

    label(session, 2)
    second = session.train_and_evaluate()

    assert session.labeled_count == 22
    assert session.fish_count + session.trash_count == 22
    assert second.total_count == first.total_count == 16
    assert second.accuracy >= first.accuracy


def test_reset_limpa_rotulos_e_volta_ao_primeiro_item():
    session = FishTrashSession()
    label(session, 4)
    session.train_and_evaluate()
    session.reset()
    assert session.labeled_count == 0
    assert not session.can_train()[0]
    assert session.current_item().item_id == 1
