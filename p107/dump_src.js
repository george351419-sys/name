const fs=require("fs"),path=require("path");
const ROOT=path.resolve(__dirname,"../..");
global.window=global;global.globalThis=global;
eval(fs.readFileSync(path.join(ROOT,"web/data.js"),"utf8"));const D=global.DATA;
eval(fs.readFileSync(path.join(ROOT,"web/app.js"),"utf8"));
process.stdout.write(APP.tieSrc());
