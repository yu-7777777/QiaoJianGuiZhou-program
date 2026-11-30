const questions = [
 ['在哪里','位于哪里|位置|在哪',b=>b[4]],
 ['是什么桥型','桥型|结构类型',b=>b[1]],
 ['主跨是多少','主跨|主跨多长',b=>b[2]+' 米'],
 ['何时通车','通车时间|什么时候通车',b=>b[3].replace('.',' 年 ')+' 月'],
 ['属于哪条高速','所在通道|所在高速',b=>b[5]],
 ['怎样承重','如何承重',b=>b[6]?'斜拉索连接桥面与桥塔，将荷载传至桥塔及基础。':'吊索把桥面荷载传给主缆，桥塔承压，两端锚碇承担主缆拉力。'],
 ['什么是主跨','','主跨指主要跨越障碍物的桥跨跨度。'],
 ['吊索有什么作用','','悬索桥的吊索连接加劲梁和主缆，主要承受拉力。'],
 ['主缆有什么作用','','主缆承受拉力，经塔顶延伸至两岸锚碇。'],
 ['锚碇有什么作用','','锚碇把主缆端部拉力传给地基。'],
 ['钢桁梁如何工作','','上下弦杆与腹杆组成三角形单元，共同承受桥面传来的荷载。'],
 ['桥塔如何传力','','桥塔将上部结构传来的荷载传给基础。'],
 ['什么是斜拉桥','','斜拉索从桥塔直接连接主梁，为主梁提供支承。'],
 ['如何看三维近景','','选择花江峡谷大桥，再点钢桁梁近景。拖动环绕，滚轮缩放。'],
 ['如何比较通行时间','','选择同一起讫点，比较原路线和新路线的单程用时。'],
 ['如何计算百趟节约车时','','原路线减新路线的分钟数，乘以 100 趟，再除以 60。'],
 ['经济账本使用什么数据','','平台使用通车报道与县域公开统计。通行时间按报道的起讫点解读，县域指标保留原单位和统计年份。'],
 ['为什么需要对照县','','同期宏观变化也会影响县域经济，选择通车前趋势相近的县有助于区分这些影响。'],
 ['什么是双重差分','DID','先算通车县的前后变化，再减去对照县同期变化。因果解释依赖平行趋势等条件。'],
 ['什么是溢出效应','','相邻腹地也可能因交通改善而受益，例如农产品进城时间缩短。'],
 ['什么是虹吸效应','','交通改善后，消费或就业可能更多集中到枢纽，需要分地区检验。'],
 ['如何观察物流变化','','可比较货运量、运价与运输用时，同时核对统计口径和同期投资。'],
 ['地图能做什么','','点选六个示意点位，可直接进入相应图鉴。'],
 ['模型用什么制作','','花江峡谷大桥使用 Blender 建模，导出 GLB，在 Three.js 中加载。']
];
function normalizeQuestion(text){return text.toLowerCase().replace(/[\s，。？！?！、：]/g,'').replace(/^请问/,'')}
async function answer(text, bridge){
 let query=normalizeQuestion(text);
 const named=bridges.find(b=>query.includes(b[0]));
 if(named){bridge=named;query=query.replace(named[0],'').replace(/^的/,'')}
 const row=questions.find(([q,aliases])=>[q,...aliases.split('|').filter(Boolean)].some(s=>normalizeQuestion(s)===query));
 if(!row)return '未收录';
 return typeof row[2]==='function'?bridge[0]+' · '+row[2](bridge):row[2];
}
const library=$('library');library.add(new Option('浏览全部收录问题',''));
questions.forEach(([q])=>library.add(new Option(q+'？',q)));
library.onchange=()=>{if(library.value){$('question').value=library.value;$('query').requestSubmit()}};
$('query').onsubmit=async e=>{e.preventDefault();const text=$('question').value,index=current;const result=await answer(text,bridges[index]);if(index===current&&text===$('question').value)$('answer').textContent=result};
