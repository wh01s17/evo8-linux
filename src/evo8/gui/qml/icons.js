.pragma library

// Icons to tell the inputs apart. The key is what state.json keeps, so an
// entry can change its glyph or label but not its key.
var ALL = [
    { key: "microfono", label: "Micrófono", glyph: "󰍬" },
    { key: "voz", label: "Voz", glyph: "󰗋" },
    { key: "guitarra-electrica", label: "Guitarra eléctrica o bajo", glyph: "󰋄" },
    { key: "guitarra-acustica", label: "Guitarra acústica", glyph: "󰝱" },
    { key: "teclado", label: "Piano o teclado", glyph: "󰙽" },
    { key: "sintetizador", label: "Sintetizador o MIDI", glyph: "󰣲" },
    { key: "percusion", label: "Percusión", glyph: "󱁎" },
    { key: "violin", label: "Violín o cuerdas", glyph: "󰘏" },
    { key: "trompeta", label: "Trompeta", glyph: "󱂖" },
    { key: "saxofon", label: "Saxofón", glyph: "󰘉" },
    { key: "tornamesa", label: "Tornamesa", glyph: "󰦚" },
    { key: "casete", label: "Casete", glyph: "󰧔" },
    { key: "radio", label: "Radio", glyph: "󰐹" },
    { key: "amplificador", label: "Amplificador o parlante", glyph: "󰓃" },
    { key: "musica", label: "Música", glyph: "󰝚" },
    { key: "computador", label: "Computador", glyph: "󰌢" },
    { key: "telefono", label: "Teléfono", glyph: "󰄜" },
    { key: "consola", label: "Consola de juegos", glyph: "󰊗" },
    { key: "television", label: "Televisor", glyph: "󰔂" },
    { key: "camara", label: "Cámara", glyph: "󰄀" }
]

function find(key) {
    for (var i = 0; i < ALL.length; i++) if (ALL[i].key === key) return ALL[i]
    return null
}
