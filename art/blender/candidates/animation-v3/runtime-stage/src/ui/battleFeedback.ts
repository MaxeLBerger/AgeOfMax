export interface DefeatContext {
  recruitedUnits?: number;
  recentBlockedRecruitments?: number;
  goldRemaining?: number;
  cheapestUnitCost?: number;
  enemyFortress?: number;
}

/** Advice follows commands and remaining resources, not the number of kills. */
export function defeatTip(result: DefeatContext): string {
  if (result.recruitedUnits === 0) return 'Tipp: Ohne eigene Truppen fällt jede Basis. Rekrutiere früh mit Q W E R.';
  if ((result.recentBlockedRecruitments ?? 0) >= 3) {
    return 'Tipp: Bei blockiertem Ausgang entlasten Türme und Fähigkeiten deine Front.';
  }
  if ((result.cheapestUnitCost ?? 0) > 0 && (result.goldRemaining ?? 0) >= result.cheapestUnitCost! * 3) {
    return 'Tipp: Setze übriges Gold früh für Truppen und Turmausbau ein.';
  }
  if ((result.enemyFortress ?? 1) < 0.5) {
    return 'Tipp: Schütze deine Fernkämpfer auf dem Weg zur angeschlagenen Festung.';
  }
  return 'Tipp: Halte Fernkämpfer hinter einer starken Front.';
}
