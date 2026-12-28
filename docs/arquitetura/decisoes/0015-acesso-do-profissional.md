# 0015 — Acesso do profissional

Data: 28/12/2026 · Status: aceita

## Contexto
A equipe precisa consultar a própria agenda (RF04), sem acesso à gestão do salão.

## Opções
1. Convite por e-mail: a pessoa cria a própria senha.
2. O dono define a senha e repassa.
3. Link de acesso sem senha, só de leitura.

## Decisão
Convite por e-mail, com link de 48 horas que usa o mesmo mecanismo da recuperação de senha. Cada login é ligado a uma pessoa da equipe.

O profissional consulta a própria agenda e marca "Realizado" ou "Faltou". Não recebe o telefone das clientes e não agenda, remarca nem cancela.

## Consequências
- O dono nunca conhece a senha da pessoa.
- O ambiente precisa de SMTP para convidar.
- Um e-mail vale para um salão só.
- A permissão é conferida na API; o painel apenas esconde o que não se aplica.
