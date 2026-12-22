// WhatsApp do Jota Contador, só números, com 55 e DDD ("5511999999999"). Vazio: o WhatsApp abre a lista e pergunta o contato.
const NUMERO = "551140048006";
const MOTIVOS = { entrada: ["Cliente", "Venda", "Serviço", "Reembolso"], saida: ["Padaria", "Mercado", "Transporte", "Contas"] };
const VALE = 120000;   // depois de 2 minutos sem toque, o próximo valor começa do zero

const GROUND = "#121214", WELL = "#2C2C31", INK = "#FFFFFF", DARK = "#121214", ACCENT = "#F4CE23";
const TIPOS = { entrada: { nome: "Entrada", icon: "arrow-down", cor: "#7BE0A8" }, saida: { nome: "Saída", icon: "arrow-up", cor: "#FF9C87" } };
const MEIOS = { pix: "Pix", credito: "Crédito" };
const FULL = { maxWidth: "infinity", maxHeight: "infinity" };

const valorDe = ctx => (ctx.now - ctx.state.em >= VALE ? "" : ctx.state.valor);
const motivoDe = ctx => (valorDe(ctx) || ctx.now - ctx.state.em < VALE ? ctx.state.motivo : null);
const numero = v => Number(v.replace(",", ".")) || 0;
const reais = n => { const [a, b] = n.toFixed(2).split("."); return "R$ " + a.replace(/\B(?=(\d{3})+$)/g, ".") + "," + b; };
function link(ctx) {
  const s = ctx.state, motivo = motivoDe(ctx);
  const texto = TIPOS[s.tipo].nome + " de " + reais(numero(valorDe(ctx))) + " no " + MEIOS[s.meio] + (motivo ? " - " + motivo : "");
  return "https://wa.me/" + NUMERO + "?text=" + encodeURIComponent(texto);
}
function toque(ctx, valor) {
  ctx.state.motivo = motivoDe(ctx);
  ctx.state.valor = valor;
  ctx.state.em = ctx.now;
}

const t = (s, font, color = INK, o = {}) => Text(s, { font, weight: "semibold", color, lineLimit: 1, ...o });
const placa = (h, cor, ...kids) => HStack({ spacing: 6, maxWidth: "infinity", height: h, background: cor, cornerRadius: 12 }, kids);
const tecla = (h, action, args, rotulo, o = {}) => Button({ action, args, maxWidth: "infinity", ...o }, placa(h, WELL, rotulo));
const limpar = (ctx, h) => tecla(h, "limpar", {}, Icon("x", { label: "Limpar", font: 17, weight: "semibold", color: INK }), { hidden: !valorDe(ctx) });
const opcao = (h, on, action, args, nome, font) => Button({ action, args, maxWidth: "infinity", label: nome + (on ? ", marcado" : ", não marcado") }, placa(h, on ? INK : WELL, t(nome, font, on ? DARK : INK)));
const tipos = (ctx, h, font) => Object.keys(TIPOS).map(k => opcao(h, ctx.state.tipo === k, "tipo", { para: k }, TIPOS[k].nome, font));
const meios = (ctx, h, font) => Object.keys(MEIOS).map(k => opcao(h, ctx.state.meio === k, "meio", { para: k }, MEIOS[k], font));
const trocaMeio = (ctx, h) => tecla(h, "meio", { para: ctx.state.meio === "pix" ? "credito" : "pix" }, t(MEIOS[ctx.state.meio], 13));
// Sem valor, o botão fica apagado no mesmo lugar e não abre nada.
function enviar(ctx, h, nome) {
  const pronto = numero(valorDe(ctx)) > 0, cor = pronto ? DARK : "#D9C97A";
  const corpo = placa(h, pronto ? ACCENT : "#3D3615", nome ? t(nome, 15, cor) : null, Icon("paper-plane-right", { ...(nome ? {} : { label: "Enviar" }), font: 17, style: "fill", color: cor }));
  return pronto ? Link(link(ctx), { maxWidth: "infinity" }, corpo) : corpo;
}

// O visor da maquininha: a cor e a seta dizem se entra ou sai.
function visor(ctx, h, font, completo) {
  const T = TIPOS[ctx.state.tipo], motivo = motivoDe(ctx);
  return VStack({ align: "leading", spacing: 2, maxWidth: "infinity", height: h, frameAlign: "leading", padding: { horizontal: 12 }, background: T.cor, cornerRadius: 12 },
    HStack({ spacing: 4 }, t(T.nome + (completo ? " · " + MEIOS[ctx.state.meio] + (motivo ? " · " + motivo : "") : ""), 15, DARK), Icon(T.icon, { font: 15, weight: "bold", color: DARK })),
    Text("R$ " + (valorDe(ctx) || "0"), { font, weight: "bold", color: DARK, lineLimit: 1, minScale: 0.6, contentTransition: "numericText", accentable: true, privacy: true }));
}
function teclado(ctx, h) {
  const d = n => tecla(h, "digito", { n }, t(String(n), 20));
  const virgula = tecla(h, "virgula", {}, t(",", 20, INK, { label: "Vírgula" }));
  return VStack({ spacing: 8, maxWidth: "infinity" }, [[d(1), d(2), d(3), d(0)], [d(4), d(5), d(6), virgula], [d(7), d(8), d(9), limpar(ctx, h)]].map(r => HStack({ spacing: 8 }, r)));
}
function motivos(ctx, h) {
  const m = MOTIVOS[ctx.state.tipo], b = nome => opcao(h, motivoDe(ctx) === nome, "motivo", { nome }, nome, 15);
  return [HStack({ spacing: 8 }, b(m[0]), b(m[1])), HStack({ spacing: 8 }, b(m[2]), b(m[3]))];
}

widget = {
  layout: 2,
  initialState: { tipo: "saida", meio: "pix", valor: "", motivo: null, em: 0 },
  timeline(ctx) { const fim = ctx.state.em + VALE; return fim > ctx.now ? [{ at: fim + 1000, state: {} }] : []; },
  leftOut: { small: ["digito", "virgula", "motivo"], medium: ["somar", "motivo"], large: ["somar", "motivo"], extraLarge: ["somar"] },
  actions: {
    digito(ctx, { n }) {
      const v = valorDe(ctx), [a, b] = v.split(",");
      if (b === undefined ? a.length >= 5 : b.length >= 2) return toque(ctx, v);
      toque(ctx, v === "0" || v === "" ? (n ? String(n) : "") : v + n);
    },
    virgula(ctx) { const v = valorDe(ctx); toque(ctx, v.includes(",") ? v : (v || "0") + ","); },
    somar(ctx, { n }) { toque(ctx, String(Math.min(99999, Math.round((numero(valorDe(ctx)) + n) * 100) / 100)).replace(".", ",")); },
    limpar(ctx) { toque(ctx, ""); ctx.state.motivo = null; },
    tipo(ctx, { para }) { if (ctx.state.tipo !== para) ctx.state.motivo = null; ctx.state.tipo = para; },
    meio(ctx, { para }) { ctx.state.meio = para; },
    motivo(ctx, { nome }) { const era = motivoDe(ctx); toque(ctx, valorDe(ctx)); ctx.state.motivo = era === nome ? null : nome; },
  },
  extraWide: ctx => widget.render(ctx),
  render(ctx) {
    const f = ctx.family, linha = (...k) => HStack({ spacing: 8, maxWidth: "infinity" }, k), coluna = (...k) => VStack({ spacing: 8, ...FULL }, k);
    const root = { containerBackground: { linear: [GROUND, GROUND] }, tint: ACCENT, color: INK, design: "rounded", ...FULL };
    if (f === "small") return VStack({ ...root, spacing: 8 },
      Button({ action: "tipo", args: { para: ctx.state.tipo === "saida" ? "entrada" : "saida" }, maxWidth: "infinity" }, visor(ctx, 50, 20)),
      linha(tecla(32, "somar", { n: 1 }, t("+1", 15)), tecla(32, "somar", { n: 10 }, t("+10", 15)), limpar(ctx, 32)),
      linha(trocaMeio(ctx, 32), enviar(ctx, 32)));
    if (f === "medium") return HStack({ ...root, spacing: 8 },
      coluna(visor(ctx, 50, 20), linha(tipos(ctx, 32, 13)), linha(trocaMeio(ctx, 32), enviar(ctx, 32))),
      VStack({ width: 168 }, teclado(ctx, 38)));
    const escolhas = h => linha(tipos(ctx, h, 15), meios(ctx, h, 15)), envia = enviar(ctx, 44, "Enviar ao Jota Contador");
    if (f === "large") return VStack({ ...root, spacing: 8 }, visor(ctx, 77, 34, true), escolhas(36), teclado(ctx, 43), envia);
    if (f === "extraLarge") return VStack({ ...root, spacing: 8 }, visor(ctx, 96, 48, true), escolhas(40), motivos(ctx, 40), teclado(ctx, 68), envia);
    return HStack({ ...root, spacing: 32 }, coluna(visor(ctx, 130, 48, true), escolhas(40), motivos(ctx, 40), envia), coluna(teclado(ctx, 103)));
  },
};
