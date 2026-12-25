def normalize_phone(value: str) -> str:
    """Formato +código do país. Devolve o nono dígito a celulares brasileiros.

    A Meta pode informar o número de um celular do Brasil sem o 9, o que criaria dois
    cadastros para a mesma pessoa.
    """
    digits = "".join(c for c in value if c.isdigit())
    if digits.startswith("55") and len(digits) == 12 and digits[4] in "6789":
        digits = digits[:4] + "9" + digits[4:]
    return f"+{digits}"
