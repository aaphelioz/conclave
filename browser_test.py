"""Executar com banco dedicado a testes e build pronto."""

import subprocess, sys, time, os
from playwright.sync_api import sync_playwright

url = "http://127.0.0.1:8051"


def launch():
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "server:app",
            "--port",
            "8051",
            "--log-level",
            "warning",
        ]
    )
    time.sleep(1.4)
    return proc


def click(p, label):
    p.get_by_role("button", name=label, exact=True).click()


def see(p, s):
    p.get_by_text(s, exact=True).first.wait_for()


def run():
    global proc
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or None)
        a = b.new_page(viewport={"width": 1280, "height": 810})
        z = b.new_page(viewport={"width": 390, "height": 844})
        for p in [a, z]:
            p.set_default_timeout(5000)
            p.on("pageerror", lambda e: print(e))
            p.on("dialog", lambda d: d.accept())
        a.goto(url)
        see(a, "Criar sala")
        a.wait_for_timeout(650)
        a.screenshot(path="home.png")
        click(a, "Criar sala")
        a.get_by_placeholder("Seu nome").fill("Aurora")
        click(a, "Criar")
        see(a, "Copiar convite")
        z.goto(a.url.split("#")[0])
        z.get_by_placeholder("Seu nome").fill("Bento")
        click(z, "Entrar")
        see(z, "Estou pronto")
        click(a, "Estou pronto")
        z.wait_for_timeout(180)
        click(z, "Estou pronto")
        click(a, "Iniciar partida")
        for p in (a, z):
            p.locator(".board").wait_for()
        z.get_by_role("button", name="Chat").click()
        z.get_by_placeholder("Mensagem").fill("Olá!")
        click(z, "Enviar")
        a.get_by_role("button", name="Chat").click()
        a.get_by_text("Olá!").wait_for()
        a.wait_for_timeout(500)
        a.screenshot(path="mesa.png")
        z.screenshot(path="celular.png", full_page=True)
        hands = [p.locator(".mine").inner_text() for p in [a, z]]
        proc.terminate()
        proc.wait()
        proc = launch()
        for p, h in zip([a, z], hands):
            p.reload()
            p.locator(".board").wait_for()
            assert p.locator(".mine").inner_text() == h
            assert p.evaluate("document.body.scrollWidth<=innerWidth")
        first = a if a.get_by_text("Sua vez", exact=True).count() else z
        other = z if first == a else a
        first.locator(".actions button").nth(1).click()
        other.get_by_text("Bloquear · Duque").click()
        click(first, "Desafiar")
        for _ in range(45):
            time.sleep(0.12)
            if a.get_by_text("Revanche").count():
                break
            for p in (a, z):
                if p.locator(".actions").count():
                    if p.locator(".actions button").nth(2).is_enabled():
                        p.locator(".actions button").nth(2).click()
                        p.locator(".target").click()
                    else:
                        p.locator(".actions button").first.click()
                    break
                if p.get_by_text(
                    "Revelar uma influência", exact=False
                ).count() and p.locator(".center p").first.inner_text().endswith(
                    "Aurora" if p == a else "Bento"
                ):
                    p.locator(".mine button").first.click()
                    break
        click(a, "Revanche")
        see(z, "Estou pronto")
        click(z, "Estou pronto")
        click(a, "Iniciar partida")
        z.locator(".board").wait_for()
        print(
            "OK: convite, chat, privacidade da mão após reinício, bloqueio, desafio, vitória, revanche."
        )
        solo = b.new_page()
        solo.goto(url)
        click(solo, "Jogar")
        click(solo, "Treinamento")
        solo.get_by_placeholder("Seu nome").fill("Teste")
        click(solo, "Começar treino")
        solo.locator(".board").wait_for(timeout=5000)
        solo.locator(".center").get_by_text("Sua vez").or_(
            solo.get_by_role("button", name="Aceitar")
        ).first.wait_for(timeout=6000)
        print("OK: treinamento")
        b.close()


if __name__ == "__main__":
    proc = launch()
    try:
        run()
    finally:
        proc.terminate()
        proc.wait()
