"""Servidor local da demonstracao. So usa a biblioteca padrao do Python.

    python3 servidor.py            # abre em http://127.0.0.1:8642
    python3 servidor.py --porta 9000

Escuta somente em 127.0.0.1: nada fica exposto na rede.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import subprocess
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from patience_diff import ALGORITMOS, dividir_linhas, explicar, explicar_alinhamento, metricas, unificado, validar
from patience_diff import benchmark, repositorio
from patience_diff.alinhamento import GrandeDemais
from patience_diff.exemplos import EXEMPLOS
from patience_diff.modelo import hunks

RAIZ = Path(__file__).resolve().parent
WEB = RAIZ / "web"
RESULTADOS = RAIZ / "resultados"
LIMITE_TEXTO = 2_000_000  # 2 MB por arquivo colado


def comparar(antigo: str, novo: str, contexto: int = 3) -> dict:
    a, b = dividir_linhas(antigo), dividir_linhas(novo)
    saida = {"linhas_antigo": len(a), "linhas_novo": len(b), "algoritmos": {}}
    for nome, funcao in ALGORITMOS.items():
        try:
            t0 = time.perf_counter()
            ops = funcao(a, b)
            ms = (time.perf_counter() - t0) * 1000
        except GrandeDemais as e:
            saida["algoritmos"][nome] = {"erro": str(e)}
            continue
        saida["algoritmos"][nome] = {
            "ms": round(ms, 3),
            "valido": validar(a, b, ops),
            "metricas": metricas(ops, contexto),
            "hunks": [h.para_dict() for h in hunks(ops, contexto)],
            "unificado": unificado(ops, contexto, "antigo", "novo"),
        }
    return saida


def eh_repo_git(caminho: str) -> bool:
    try:
        r = subprocess.run(["git", "-C", caminho, "rev-parse", "--is-inside-work-tree"],
                           capture_output=True, text=True)
        return r.returncode == 0 and r.stdout.strip() == "true"
    except FileNotFoundError:
        return False


class Manipulador(BaseHTTPRequestHandler):
    server_version = "PatienceDiff/1.0"

    def log_message(self, formato, *args):
        print(f"[{self.log_date_time_string()}] {formato % args}")

    # ---------- respostas ----------
    def _json(self, dados, status=200):
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _arquivo(self, caminho: Path):
        tipo = mimetypes.guess_type(caminho.name)[0] or "application/octet-stream"
        if tipo.startswith("text/") or tipo in ("application/javascript", "application/json"):
            tipo += "; charset=utf-8"
        dados = caminho.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(dados)

    def _corpo(self) -> dict:
        tam = int(self.headers.get("Content-Length") or 0)
        if tam > 2 * LIMITE_TEXTO + 10_000:
            raise ValueError("conteudo grande demais")
        return json.loads(self.rfile.read(tam) or b"{}")

    # ---------- GET ----------
    def do_GET(self):
        rota = self.path.split("?", 1)[0]
        if rota == "/api/exemplos":
            return self._json(EXEMPLOS)
        if rota == "/api/resultados":
            itens = []
            for arq in sorted(RESULTADOS.glob("*.json")):
                try:
                    dados = json.loads(arq.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    continue
                tipo = "repositorio" if "arquivos" in dados else "benchmark" if "series" in dados else "outro"
                itens.append({"nome": arq.name, "tipo": tipo, "dados": dados})
            return self._json(itens)

        alvo = (WEB / ("index.html" if rota in ("/", "") else rota.lstrip("/"))).resolve()
        if WEB in alvo.parents or alvo == WEB / "index.html":
            if alvo.is_file():
                return self._arquivo(alvo)
        self._json({"erro": "nao encontrado"}, 404)

    # ---------- POST ----------
    def do_POST(self):
        rota = self.path.split("?", 1)[0]
        try:
            corpo = self._corpo()
            if rota == "/api/diff":
                antigo, novo = corpo.get("antigo", ""), corpo.get("novo", "")
                if len(antigo) > LIMITE_TEXTO or len(novo) > LIMITE_TEXTO:
                    return self._json({"erro": "texto grande demais (limite 2 MB)"}, 413)
                return self._json(comparar(antigo, novo, int(corpo.get("contexto", 3))))

            if rota == "/api/lis":
                a = dividir_linhas(corpo.get("antigo", ""))
                b = dividir_linhas(corpo.get("novo", ""))
                return self._json(explicar(a, b))

            if rota == "/api/tabela":
                a = dividir_linhas(corpo.get("antigo", ""))
                b = dividir_linhas(corpo.get("novo", ""))
                try:
                    return self._json(explicar_alinhamento(a, b))
                except GrandeDemais as e:
                    return self._json({"erro": str(e)}, 400)

            if rota == "/api/benchmark":
                modo = corpo.get("modo", "rapido")
                if modo not in benchmark.TAMANHOS:
                    return self._json({"erro": "modo invalido"}, 400)
                return self._json(benchmark.rodar(modo, memoria=bool(corpo.get("memoria", True))))

            if rota == "/api/repositorio":
                caminho = os.path.expanduser(str(corpo.get("caminho", "")).strip())
                if not caminho or not os.path.isdir(caminho) or not eh_repo_git(caminho):
                    return self._json({"erro": "a pasta informada nao e um repositorio git"}, 400)
                n = max(1, min(int(corpo.get("commits", 50)), 1000))
                return self._json(repositorio.analisar(caminho, n, conferir_git=bool(corpo.get("conferir_git", True))))

            if rota == "/api/repositorio/arquivo":
                caminho = os.path.expanduser(str(corpo.get("caminho", "")).strip())
                commit, arquivo = str(corpo.get("commit", "")), str(corpo.get("arquivo", ""))
                if not eh_repo_git(caminho) or not commit.isalnum():
                    return self._json({"erro": "repositorio ou commit invalido nesta maquina"}, 400)
                antes = repositorio._conteudo(caminho, f"{commit}^", arquivo)
                depois = repositorio._conteudo(caminho, commit, arquivo)
                if antes is None or depois is None:
                    return self._json({"erro": "nao consegui ler o arquivo nesse commit"}, 404)
                return self._json({"antigo": antes, "novo": depois})

            self._json({"erro": "rota desconhecida"}, 404)
        except Exception as e:  # mostra o erro na pagina em vez de derrubar o servidor
            traceback.print_exc()
            self._json({"erro": f"{type(e).__name__}: {e}"}, 500)


def main():
    p = argparse.ArgumentParser(description="Servidor da demonstracao Patience Diff")
    p.add_argument("--porta", type=int, default=8642)
    p.add_argument("--abrir", action="store_true", help="abre o navegador automaticamente")
    args = p.parse_args()
    servidor = ThreadingHTTPServer(("127.0.0.1", args.porta), Manipulador)
    url = f"http://127.0.0.1:{args.porta}"
    print(f"Patience Diff rodando em {url}  (Ctrl+C para parar)")
    if args.abrir:
        webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nencerrado")


if __name__ == "__main__":
    main()
