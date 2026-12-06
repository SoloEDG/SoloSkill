import type {Band} from '../../../shared/document';
import {bandName} from '../model/bands';
export function ExposureKey({band}:{band:Band}) {return <div className="exposure-key"><span className={'band-dot '+band}/>{bandName(band)}<span>原始采集</span></div>;}
