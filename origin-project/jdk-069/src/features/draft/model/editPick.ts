import type { LoomDocument, Pick } from '../../../shared/document';

function replacePick(document: LoomDocument, row: number, transform: (pick: Pick) => Pick): LoomDocument {
  if (!document.picks[row]) return document;
  const pick = transform(document.picks[row]);
  if (pick === document.picks[row]) return document;
  return {
    ...document,
    picks: document.picks.map((current, index) => index === row ? pick : current),
  };
}

export function toggleLift(document: LoomDocument, row: number, end: number): LoomDocument {
  if (!Number.isInteger(end) || end < 0 || end >= document.warp.length) return document;
  return replacePick(document, row, pick => ({
    ...pick,
    lift: pick.lift.map((up, index) => index === end ? !up : up),
  }));
}

export function changeWeft(document: LoomDocument, row: number, yarn: number): LoomDocument {
  if (!document.yarns[yarn]) return document;
  return replacePick(document, row, pick => pick.yarn === yarn ? pick : { ...pick, yarn });
}

export function plainPick(document: LoomDocument, row: number): LoomDocument {
  return replacePick(document, row, pick => {
    const lift = pick.lift.map((_, end) => (end + row) % 2 === 0);
    return lift.some((up, end) => up !== pick.lift[end]) ? { ...pick, lift } : pick;
  });
}
