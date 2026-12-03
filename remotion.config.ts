import {Config} from '@remotion/cli/config';

// Configuração enxuta para a máquina local (headless Linux).
// Ajuste a concorrência se o render ficar sem memória.
Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(92);
Config.setOverwriteOutput(true);
Config.setConcurrency(2);
