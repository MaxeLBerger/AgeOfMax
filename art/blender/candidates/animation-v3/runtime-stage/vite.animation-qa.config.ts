import { mergeConfig } from 'vite';
import { resolve } from 'node:path';
import currentQA from './e2e/vite.config';
const stage = "G:\\Repositories\\AgeOfMax\\art\\blender\\candidates\\animation-v3\\runtime-stage", root = "G:\\Repositories\\AgeOfMax";
export default mergeConfig(currentQA, {root:stage,base:'/',publicDir:resolve(stage,'public'),cacheDir:resolve(stage,'.cache/vite-qa'),server:{host:'127.0.0.1',port:5193,strictPort:true,open:false,hmr:false,fs:{allow:[stage,resolve(root,'node_modules')]}}});
