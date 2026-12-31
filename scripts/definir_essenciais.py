from __future__ import annotations

import csv
from pathlib import Path


LEIS = """
1.060/1950 4.591/1964 4.717/1965 4.737/1965 5.172/1966 5.474/1968 5.478/1968 5.889/1973 6.015/1973 6.019/1974 6.404/1976 6.515/1977 6.766/1979 6.830/1980 7.210/1984 7.347/1985 7.357/1985 7.716/1989 7.783/1989 7.960/1989 7.998/1990 8.036/1990 8.069/1990 8.072/1990 8.078/1990 8.080/1990 8.112/1990 8.137/1990 8.212/1991 8.213/1991 8.245/1991 8.429/1992 8.742/1993 8.906/1994 8.935/1995 8.987/1995 9.096/1995 9.099/1995 9.278/1996 9.279/1996 9.296/1996 9.307/1996 9.455/1997 9.503/1997 9.504/1997 9.514/1997 9.605/1998 9.609/1998 9.610/1998 9.613/1998 9.656/1998 9.784/1999 9.868/1999 9.882/1999 9.985/2000 10.257/2001 10.259/2001 10.406/2002 10.741/2003 10.826/2003 10.931/2004 11.079/2005 11.101/2005 11.340/2006 11.343/2006 11.417/2006 11.419/2006 11.804/2008 12.016/2009 12.153/2009 12.288/2010 12.318/2010 12.527/2011 12.529/2011 12.651/2012 12.846/2013 12.850/2013 12.965/2014 13.105/2015 13.140/2015 13.146/2015 13.303/2016 13.465/2017 13.709/2018 13.869/2019 13.874/2019 14.133/2021
""".split()

DECRETO_LEIS = ["4.657/1942", "2.848/1940", "3.689/1941", "5.452/1943", "3.688/1941", "911/1969"]
COMPLEMENTARES = ["64/1990", "87/1996", "95/1998", "101/2000", "116/2003", "123/2006", "150/2015", "214/2025"]
DECRETOS = ["3.048/1999", "7.962/2013", "11.034/2022"]


def split(value: str) -> tuple[str, int, int]:
    numero, ano = value.split("/")
    return numero, int(numero.replace(".", "")), int(ano)


def row(tipo: str, value: str, slug: str | None = None) -> dict[str, str]:
    numero, _, ano = split(value)
    if slug is None:
        slug = numero.replace(".", "")
    return {
        "urn": f"urn:lex:br:federal:{tipo}:{ano}-01-01;{numero.replace('.', '')}",
        "tipo": tipo,
        "numero": numero,
        "ano": str(ano),
        "data": "",
        "titulo": "",
        "slug": slug,
        "status": "desconhecida",
    }


def main() -> None:
    rows = [{"urn": "urn:lex:br:federal:constituicao:1988-10-05;1988", "tipo": "Constituição", "numero": "1988", "ano": "1988", "data": "1988-10-05", "titulo": "Constituição da República Federativa do Brasil", "slug": "constituicao", "status": "desconhecida"}]
    rows += [row("decreto-lei", value) for value in DECRETO_LEIS]
    rows += [row("lei-complementar", value) for value in COMPLEMENTARES]
    rows += [row("lei", value) for value in LEIS]
    rows += [row("decreto", value) for value in DECRETOS]
    assert len(rows) == 105, len(rows)
    out = Path("dados/essenciais.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"ESSENCIAIS={len(rows)}")
    print(f"ARQUIVO={out.as_posix()}")


if __name__ == "__main__":
    main()
