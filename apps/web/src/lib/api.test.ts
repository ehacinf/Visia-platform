import {describe,expect,it} from 'vitest'; import {labelStatus} from './api';
describe('presentación de estados',()=>{it('traduce estados operacionales',()=>{expect(labelStatus('offline')).toBe('Desconectado');expect(labelStatus('acknowledged')).toBe('Reconocido')});it('conserva estados extensibles desconocidos',()=>expect(labelStatus('custom_state')).toBe('custom_state'))});

