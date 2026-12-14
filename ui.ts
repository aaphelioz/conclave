export const roles = [
  "Duque",
  "Assassino",
  "Capitão",
  "Embaixador",
  "Condessa",
];
export const powers = [
  "Imposto · recebe 3 moedas. Bloqueia ajuda externa.",
  "Assassinato · paga 3 para tirar uma influência.",
  "Roubo · toma até 2 moedas. Bloqueia roubo.",
  "Troca · compra 2 cartas e devolve 2. Bloqueia roubo.",
  "Bloqueia assassinato.",
];
export const actions = [
  "Renda",
  "Ajuda externa",
  "Golpe",
  "Imposto",
  "Assassinato",
  "Roubo",
  "Troca",
];
export const targets = [2, 4, 5];
export const defense: Record<string, string[]> = {
  "Ajuda externa": ["Duque"],
  Assassinato: ["Condessa"],
  Roubo: ["Capitão", "Embaixador"],
};
export function reason(i: number, gold: number) {
  if (gold >= 10 && i !== 2) return "Golpe obrigatório";
  if (i === 2 && gold < 7) return "Exige 7 moedas";
  if (i === 4 && gold < 3) return "Exige 3 moedas";
  return "";
}
export function accepted(old: any, v: any) {
  return !old || old.code !== v.code || old.rev < v.rev;
}
export function id() {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), (v) =>
    v.toString(16).padStart(2, "0"),
  ).join("");
}
