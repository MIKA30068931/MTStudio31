// Le jeu, plus l'exporteur glTF : sert à sortir la scène complète vers Unreal (voir exporter.mjs).
import '../../src/jeu.js';
import { GLTFExporter } from 'three/examples/jsm/exporters/GLTFExporter.js';
window.__GLTFExporter = GLTFExporter;
