import type { NextConfig } from "next";

// O painel e a API ficam na mesma origem: o cookie de sessão funciona sem CORS.
const api = process.env.API_URL ?? "http://127.0.0.1:8000";

const config: NextConfig = {
  // Sem isto o painel aberto por 127.0.0.1 em desenvolvimento não carrega o JavaScript.
  allowedDevOrigins: ["127.0.0.1"],
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${api}/:path*` }];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "same-origin" },
        ],
      },
    ];
  },
};

export default config;
