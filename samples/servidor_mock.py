"""Fonte REST de mentira, para testar o URL configurado (RF3). Só biblioteca standard.

    python3 samples/servidor_mock.py          # escuta em http://localhost:9000

  /apolices        200 com samples/rest_payload.json
  /em-baixo        503 (fonte em baixo)
  /json-invalido   200 mas com texto que não é JSON
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

PAYLOAD = (Path(__file__).resolve().parent / "rest_payload.json").read_bytes()


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        rotas = {"/apolices": (200, PAYLOAD), "/em-baixo": (503, b'{"erro": "indisponivel"}'),
                 "/json-invalido": (200, b"isto nao e json")}
        status, body = rotas.get(self.path, (404, b"{}"))
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)
        print(f"GET {self.path} -> {status}", flush=True)


if __name__ == "__main__":
    print("Fonte mock em http://localhost:9000  (Ctrl+C para parar)")
    HTTPServer(("127.0.0.1", 9000), H).serve_forever()
