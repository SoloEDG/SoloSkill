import type {Folio} from '../../../shared/document';

export function FolioHeader({folio}:{folio:Folio}) {
  return <div className="folio-heading">
    <div>
      <span>海行残录 · 文献组 17</span>
      <h2>{folio.title}</h2>
    </div>
    <p>{folio.subtitle}</p>
  </div>;
}
