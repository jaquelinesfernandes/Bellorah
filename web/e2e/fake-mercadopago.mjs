// Substituto do Mercado Pago para os testes de ponta a ponta. Todo Pix fica pendente.
import { createServer } from "node:http";

const port = Number(process.env.FAKE_MP_PORT ?? 8767);
createServer((request, response) => {
  const created = request.method === "POST";
  response.writeHead(created ? 201 : 200, { "Content-Type": "application/json" });
  const pix = { transaction_data: { qr_code: "000201-PIX-DE-TESTE" } };
  response.end(
    JSON.stringify(
      created ? { id: Date.now(), point_of_interaction: pix } : { status: "pending" },
    ),
  );
}).listen(port, "127.0.0.1");
