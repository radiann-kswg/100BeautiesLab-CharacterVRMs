// Run against a trusted local CreationsDB checkout. Nothing is written or uploaded.
// node check_official_sources.mjs --db "<CreationsDB>" --numbers 4 16 20 22 25 93 85
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync, realpathSync, statSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const field = 'corefolder_PNGPath';
const primary = 'data/Works_NumberTales/DataBases/db_Primary.json';
const imageDir = 'data/Works_NumberTales/Images/DB_Primary/corefolder';
const read = file => JSON.parse(readFileSync(file, 'utf8'));
const check = (ok, reason) => { if (!ok) throw new Error(reason); };
const positive = value => Number.isSafeInteger(value) && value > 0;

function evidence({ Num, TailsUnit, AppearanceDetail }) {
    check(Array.isArray(TailsUnit) && TailsUnit.length, `#${Num} 尾の記録なし`);
    const units = TailsUnit.map(({ Count, Branches }) => {
        check(positive(Count), `#${Num} 尾数が不明`);
        const branches = (Branches ?? []).map(({ Laterality, TailCount, ClusterCount }) => {
            check(typeof Laterality === 'string' && Laterality && positive(TailCount)
                && (ClusterCount == null || positive(ClusterCount)), `#${Num} 尾の分岐が不明`);
            return { Laterality, TailCount, ClusterCount };
        });
        check(!branches.length || branches.reduce((n, b) => n + b.TailCount, 0) === Count,
            `#${Num} 分岐の合計と尾数が不一致`);
        return { Count, Branches: branches };
    });
    // Keep null (unspecified form) distinct from an explicit corefolder entry.
    // No matching evidence does not mean "no mark". Never expose attribute image paths.
    const numberMark = AppearanceDetail.flatMap(({ Formation, DesignElement, Attrs }, index) =>
        DesignElement === '#Element_NumberMark' && (Formation === 'corefolder' || Formation === null)
            ? [{ Formation, index, evidence: Attrs.map(a => a.value_JP).filter(s => typeof s === 'string' && s) }]
            : []);
    return { Num, TailsUnit: units, numberMark };
}

// CreationsDB's dry run vetoes shared opt-outs. Also withhold shared artwork for
// manual review even when the other record is only advisory. Match by the unique
// NumberTales filename, conservatively counting aliases and cross-DB references.
function checkUniqueSources(root, paths, applyCommons, parseDbCrossLinkPath) {
    const key = file => path.basename(file, '.png').toLowerCase();
    const counts = new Map(paths.map(file => [key(file), 0]));
    for (const name of readdirSync(path.join(root, 'data')).filter(name => name.startsWith('Works_'))) {
        const dir = path.join(root, 'data', name, 'DataBases');
        if (!statSync(path.join(dir, 'db_meta.json'), { throwIfNoEntry: false })) continue;
        const meta = read(path.join(dir, 'db_meta.json'));
        for (const tag of Object.keys(meta.Databases ?? {}).filter(tag => /^#DB_\w+$/.test(tag))) {
            const db = tag.slice(4);
            const file = path.join(dir, `db_${db}.json`);
            if (!statSync(file, { throwIfNoEntry: false })) continue;
            for (const record of applyCommons(read(file), meta, db)) {
                for (const value of Object.values(record.Images ?? {}).flat()) {
                    const files = typeof value === 'string' ? [value]
                        : parseDbCrossLinkPath(value?._DBCrossLinkPath)?.isoPaths ?? [];
                    for (const ref of files) {
                        const k = key(ref);
                        if (counts.has(k)) counts.set(k, counts.get(k) + 1);
                    }
                }
            }
        }
    }
    check(counts.size === paths.length && [...counts.values()].every(n => n === 1),
        '原画の参照が一意ではないため手動確認が必要');
}

async function run(args) {
    const [dbFlag, location, numbersFlag, ...ids] = args;
    check(dbFlag === '--db' && location && numbersFlag === '--numbers' && ids.length
        && new Set(ids).size === ids.length && ids.every(id => /^[1-9]\d*$/.test(id) && positive(Number(id))),
        '使い方 node check_official_sources.mjs --db <CreationsDB> --numbers 4 16 20 22 25 93');
    const root = realpathSync(location);
    const load = file => import(pathToFileURL(path.join(root, file)).href);
    const policy = await load('pkg/ai-image-policy.mjs');
    const { applyCommons } = await load('pkg/cloudflare/worker.js');
    const { patchAppearanceDetails } = await load('tools/patch-appearance-detail.mjs');
    const workDir = path.join(root, 'data/Works_NumberTales/DataBases');
    const work = read(path.join(root, 'data/db_meta.json')).CreationWorks['#Works_NumberTales'];
    const meta = read(path.join(workDir, 'db_meta.json'));
    const entry = meta.Databases['#DB_Primary'];
    // Official auto-selection excludes null, even where AI use itself is permitted.
    // Primary has no category overrides. Do not silently accept future categories.
    check([work, entry].every(item => item && [undefined, false].includes(item.AI_Optout))
        && !entry._Secondaries?.length, '作品・DBの自動選定条件が未確認または非推奨');
    const fields = [read(path.join(root, 'data/db_type.json')), read(path.join(workDir, 'db_type.json'))]
        .flatMap(schema => schema.$DefType.find(f => f.hashTag === 'Images')?.$type ?? []);
    const records = read(path.join(root, primary));
    const patches = ids.map(id => {
        const Num = Number(id);
        const hits = records.filter(r => r.Num === Num);
        check(hits.length === 1, `#${Num} のレコードを特定できない`);
        const record = applyCommons(hits, meta, 'Primary')[0];
        check(record.Progress === 'released' && !record.isPrivate, `#${Num} 公開済みの原画を確認できない`);
        policy.validateImageOptouts(record, fields);
        policy.validateAIGenerationMarks(record, fields);
        policy.validateWIPMarks(record, fields);
        const values = record.Images?.[field];
        check(Array.isArray(values) && values.length, `#${Num} の原画なし`);
        const sources = values.map(value => {
            check(typeof value === 'string' && value.startsWith(id + '/')
                && /^\d+\/[\w-]+(?:\.png)?$/.test(value)
                && policy.resolveAssetAIOptout(record, fields, field, value) === false,
                `#${Num} の原画は除外・非推奨または未確認`);
            return { field, value, note: 'コアフォルダ原画の出典照合',
                permissionNote: '自作の原画のみ。CreationsDBのAI利用指定を照合' };
        });
        const before = hits[0].AppearanceDetail;
        check(Array.isArray(before), `#${Num} の外見記録なし`);
        return { db: 'Primary', match: { Num }, before, after: before, sources };
    });
    // Use CreationsDB's record, parent, real-file and shared denial checks as one batch.
    // No write mode, temporary patch file or synthetic AppearanceDetail entry.
    const result = patchAppearanceDetails({ repoRoot: root, work: 'NumberTales', patches, apply: false });
    check(result.applied === false && result.results.length === ids.length
        && result.results.every(r => r.changes.length === 0), '原画の一括照合に失敗');
    const rows = patches.map(({ match: { Num }, sources }) => ({
        ...evidence(records.find(r => r.Num === Num)),
        corefolder_PNGPath: sources.map(({ value }) => {
            const relative = `${imageDir}/${value.replace(/\.png$/, '')}.png`;
            const file = path.join(root, relative);
            check(realpathSync(file) === file && statSync(file).nlink === 1, `#${Num} の原画は別名参照`);
            return { path: relative };
        }),
    }));
    const images = rows.flatMap(r => r.corefolder_PNGPath);
    checkUniqueSources(root, images.map(img => img.path), applyCommons, policy.parseDbCrossLinkPath);
    for (const img of images) {
        const data = readFileSync(path.join(root, img.path));
        check(data.subarray(0, 8).toString('hex') === '89504e470d0a1a0a', '原画のPNG実体なし');
        img.sha256 = createHash('sha256').update(data).digest('hex');
    }
    return rows;
}

try {
    console.log(JSON.stringify(await run(process.argv.slice(2)), null, 2));
} catch (error) {
    console.error('原画の自動選定を中止', error.message);
    process.exitCode = 1;
}
