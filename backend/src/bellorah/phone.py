def normalize_phone(value: str) -> str:
    """Formato +código do país. Devolve o nono dígito a celulares brasileiros.

    A Meta pode informar o número de um celular do Brasil sem o 9, o que criaria dois
    cadastros para a mesma pessoa.
    """
    digits = "".join(c for c in value if c.isdigit())
    if digits.startswith("55") and len(digits) == 12 and digits[4] in "6789":
        digits = digits[:4] + "9" + digits[4:]
    return f"+{digits}"


def local_phone(value: str) -> str:
    """Telefone como uma pessoa no Brasil digita: com DDD, com ou sem o 55."""
    digits = "".join(c for c in value if c.isdigit())
    if len(digits) in (10, 11):
        digits = f"55{digits}"
    if not 12 <= len(digits) <= 15:
        raise ValueError("informe o telefone com DDD")
    return normalize_phone(digits)
