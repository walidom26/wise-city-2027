import { NodeIO } from '@gltf-transform/core';

const [inputPath, outputPath] = process.argv.slice(2);
if (!inputPath || !outputPath) {
  throw new Error('Usage: node gltf_densify_accessors.mjs <input.glb> <output.glb>');
}

const io = new NodeIO();
const document = await io.read(inputPath);
const accessors = document.getRoot().listAccessors();
let expanded = 0;
for (const accessor of accessors) {
  if (accessor.getSparse()) {
    // The accessor's decoded typed array is preserved; only its storage mode changes.
    accessor.setSparse(false);
    expanded += 1;
  }
}
await io.write(outputPath, document);

// Read the output again to ensure no sparse accessors remain in the written GLB.
const verified = await io.read(outputPath);
const remaining = verified.getRoot().listAccessors().filter((accessor) => accessor.getSparse()).length;
if (remaining !== 0) {
  throw new Error(`Dense GLB validation failed: ${remaining} sparse accessors remain.`);
}
console.log(`Expanded ${expanded} sparse accessors; verified ${verified.getRoot().listAccessors().length} dense/ordinary accessors.`);
