const fs = require("node:fs");
const path = require("node:path");
process.chdir(path.resolve(__dirname, "../.."));
const asar = require("../../opendive-src/node_modules/@electron/asar");
const target = "aos-build-opendive/app";
if (!fs.existsSync(target)) asar.extractAll("Opendive-Linux-0.4.0-x64/resources/app.asar",target);
fs.cpSync("opendive-src/dist/src",target+"/dist/src",{recursive:true});
asar.createPackage(target,"aos-build-opendive/app.asar").catch(err=>{console.error(err);process.exitCode=1});
