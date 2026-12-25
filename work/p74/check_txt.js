const fs = require("fs"); const R = process.cwd() + "/";
global.window = global;
eval(fs.readFileSync(R + "web/data.js", "utf8"));
eval(fs.readFileSync(R + "web/report.js", "utf8"));
console.log("coverTxt:", REPORT.coverTxt());
