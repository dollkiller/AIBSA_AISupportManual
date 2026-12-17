// モバイル配布物へは静的画面と架空の手順だけをコピーする。
import {cpSync,readFileSync,writeFileSync} from "node:fs";
const api = process.env.KAYUI_MOBILE_API || "";
if(api && (new URL(api).protocol !== "https:" || new URL(api).origin !== api))
  throw Error("KAYUI_MOBILE_API requires an HTTPS origin without a trailing slash");
const manual = JSON.parse(readFileSync("samples/samples.json","utf8")).manual;
const config=api?{offline:false,base:api}:{offline:true,manual};
cpSync("app/static","dist",{recursive:true});
writeFileSync("dist/runtime.js","window.KAYUI = "+JSON.stringify(config)+";\n");
console.log(api ? "Mobile API: "+api : "Offline demo: "+manual.length+" rules");
