const fs = require("fs");
const token = process.env.MAPBOX_ACCESS_TOKEN || "";
fs.writeFileSync(
  "web/js/config.js",
  `const MAPBOX_TOKEN = "${token}";\n`
);
console.log("config.js written");
