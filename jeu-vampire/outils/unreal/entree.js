// Le jeu, plus l'exporteur glTF : sert à sortir la scène complète vers Unreal (voir exporter.mjs).
import '../../src/jeu.js';
import { GLTFExporter } from 'three/examples/jsm/exporters/GLTFExporter.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
window.__GLTFExporter = GLTFExporter;
window.__fusion = mergeGeometries;
