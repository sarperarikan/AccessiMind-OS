const hostPages = [
  ["wifi","Wi-Fi","Wi-Fi"], ["network","Ağ ve internet","Network and internet"],
  ["bluetooth","Bluetooth","Bluetooth"], ["display","Ekran","Display"],
  ["sound","Ses","Sound"], ["microphone","Mikrofon izinleri","Microphone permissions"],
  ["printers","Yazıcılar","Printers"],
];
type Entry = {id:string; name:string; trName?:string; categories:string[]};
export function toolCatalog(entries:Entry[], tr:boolean, host:boolean) {
  const groups = tr ? ["Sistem ayarları","Sistem araçları","Windows ayarları","Uygulamalar"]
    : ["System settings","System tools","Windows settings","Applications"];
  const items = entries.filter(e => e.id !== "accessimind-opendive").map(e => {
    const rank = e.id === "matecc" || e.id === "accessimind-language" || e.categories.includes("Settings") ? 0 :
      e.categories.includes("System") || ["mate-terminal","accessimind-store","caja-browser","mate-disk-usage-analyzer"].includes(e.id) ? 1 : 3;
    return {id:"linux:"+e.id,name:(tr && e.trName) || e.name, rank};
  });
  if (host) for (const [page,turkish,english] of hostPages) {
    items.push({id:"host:"+page,name:"Windows " + (tr ? turkish : english),rank:2});
  }
  const collator = new Intl.Collator(tr ? "tr" : "en");
  return items.sort((a,b) => a.rank-b.rank || Number(b.id==="linux:matecc")-Number(a.id==="linux:matecc")
    || collator.compare(a.name,b.name)).map(({id,name,rank}) => ({id,name,group:groups[rank]}));
}
