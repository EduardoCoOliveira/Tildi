"""
Gerador do ícone do Tildi: letra T com til (~) acima, sobre fundo verde escuro.
Retorna uma PIL.Image de 64×64 pixels.
"""

from PIL import Image, ImageDraw


def create_icon(size: int = 64) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # ─── Fundo: círculo verde escuro ─────────────────────────────────────────
    margin = 2
    draw.ellipse(
        [margin, margin, size - margin, size - margin],
        fill=(26, 120, 26, 255),
    )

    s = size / 64  # fator de escala para suportar outros tamanhos

    # ─── Letra T ─────────────────────────────────────────────────────────────
    # Barra horizontal do T
    draw.rectangle(
        [int(14 * s), int(26 * s), int(50 * s), int(33 * s)],
        fill=(255, 255, 255, 255),
    )
    # Haste vertical do T
    draw.rectangle(
        [int(28 * s), int(26 * s), int(36 * s), int(54 * s)],
        fill=(255, 255, 255, 255),
    )

    # ─── Til (~) acima do T ──────────────────────────────────────────────────
    # Curva ondulada composta por segmentos de linha brancos
    tilde_points = [
        (int(16 * s), int(19 * s)),
        (int(21 * s), int(14 * s)),
        (int(27 * s), int(22 * s)),
        (int(33 * s), int(14 * s)),
        (int(39 * s), int(22 * s)),
        (int(44 * s), int(17 * s)),
        (int(48 * s), int(19 * s)),
    ]
    draw.line(tilde_points, fill=(255, 255, 255, 255), width=max(2, int(3 * s)))

    return img


if __name__ == "__main__":
    # Teste: salva o ícone como PNG para inspeção visual
    import pathlib
    out = pathlib.Path(__file__).parent / "tildi_icon_preview.png"
    create_icon(64).save(out)
    print(f"Ícone salvo em: {out}")
