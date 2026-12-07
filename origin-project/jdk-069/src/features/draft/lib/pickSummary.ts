import type { Pick } from '../../../shared/document';

export function pickSummary(pick: Pick) {
  const raised = pick.lift.filter(Boolean).length;
  return { raised, lowered: pick.lift.length - raised };
}
