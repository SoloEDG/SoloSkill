import type {Folio,Setting,Mark} from '../../../shared/document';

export function makeMark(folio:Folio,setting:Setting,symbol:string):Mark|null {
  if (!setting.region) return null;
  return {
    id: crypto.randomUUID(),
    folio: folio.id,
    symbol,
    rect: {...setting.region},
    band: setting.band,
    offset: {...setting.offset},
    created: Date.now(),
  };
}
