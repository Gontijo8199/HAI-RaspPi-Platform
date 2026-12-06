"""Tela do módulo Gerar imagem: campo largo, microfone embutido e teclado fechável."""

from qthelpers import click, find, pump, type_text, until

from modules.gerar_imagem.module import ImageGenModule


async def open_page(make_app):
    app = make_app(modules=lambda services: [ImageGenModule(services)])
    assert await app.enter_module(app.modules[0])
    await pump(0.3)
    return app


async def test_campo_largo_com_microfone_e_botao_de_fechar_teclado(make_app):
    app = await open_page(make_app)
    window = app.window
    field = find(window, "promptField")

    assert field is not None and field.hasActiveFocus()
    assert field.property("rightPadding") == 54
    assert find(window, "micButton") is not None
    assert find(window, "generateButton") is not None

    type_text(window, "um gato")
    assert field.property("text") == "um gato"

    click(window, find(window, "hideKeyboardButton"))
    await pump(0.1)
    assert not field.hasActiveFocus()


async def test_tocar_fora_do_campo_fecha_o_teclado_e_gera_a_imagem(make_app):
    app = await open_page(make_app)
    window = app.window
    field = find(window, "promptField")

    type_text(window, "um gato")
    click(window, find(window, "imageFrame"))
    await pump(0.1)
    assert not field.hasActiveFocus()

    click(window, field)
    await pump(0.1)
    assert field.hasActiveFocus()

    click(window, find(window, "generateButton"))
    await until(
        lambda: (item := find(window, "result")) is not None and item.property("paintedWidth") > 0
    )
    assert app.modules[0].services.llm.image_prompts == ["um gato"]
