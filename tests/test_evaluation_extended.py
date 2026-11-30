"""Scientific regression tests for filters, supplied splits, and paired inference."""
import json
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import yaml

from evaluation.benchmark import prepare_v12, check_loader_parity
from evaluation.cli import main
from evaluation.ranking import evaluate
from evaluation.reporting import write_json
from evaluation.schema import PAIR, file_hash
from evaluation.statistics import analyze, bootstrap_means, generate_report
from evaluation.strata import stratified_diseases, write_strata


@pytest.fixture
def v12_tables():
    drugs = pd.DataFrame({'drug_index': [10,20,30,40,50], 'drug_id': ['A','B','C','D','E'],
                          'in_C1': True, 'in_C2': True, 'in_C2_incl_unknown': True})
    diseases = pd.DataFrame({'disease_index':[100,300], 'disease_id':['X','Y'],
                             'val_query':[True,False], 'test_query':[True,False], 'warm':[True,True]})
    pairs = pd.DataFrame([(100,10,'train',True),(300,20,'train',False),(100,20,'unknown',True),
                          (100,40,'val',False),(100,30,'test',False)],
                         columns=['disease_index','drug_index','split','undated'])
    for kind, table in [('drug',drugs),('disease',diseases)]:
        pairs[kind+'_id'] = pairs[kind+'_index'].map(table.set_index(kind+'_index')[kind+'_id'])
    return dict(pairs=pairs, drugs=drugs, diseases=diseases,
                primekg_treat_pairs=pd.DataFrame([(100,50)],columns=['disease_index','drug_index']),
                ot2106_pairs=pd.DataFrame(columns=['disease_index','drug_index']))


def test_v12_filters_and_snapshot_known_are_not_training_labels(v12_tables):
    bm = prepare_v12(**v12_tables, universe='C2', candidate_version='fixture')
    assert len(bm.splits.loc[bm.splits.split.eq('train')]) == 2
    assert ('100','50') in set(bm.known.itertuples(index=False,name=None))
    assert set(bm.unknown.itertuples(index=False,name=None)) == {('100','20')}
    scores = bm.candidates.assign(score=lambda f: 60-f.drug_id.astype(int))
    expected = {'known+unknown': 1, 'known': .5, 'none': 1/3}
    for mode, mrr in expected.items():
        result = evaluate(scores,bm.candidates,bm.splits,split='test',candidate_version='fixture',
                          protocol_profile='all-positive-index', filter_mode=mode,
                          known_pairs=bm.known, unknown_pairs=bm.unknown)
        assert result.summary['macro']['all']['mrr'] == mrr
        assert len(result.positive_ranks) == 1
        assert result.positive_ranks.iloc[0]['rank'] == round(1/mrr)
    def queries(split, filter):
        if split == 'val':
            pos, past = {40}, {10,50}
        else:
            pos, past = {30}, {10,40,50}
        return {100:(pos, set() if filter=='none' else past|({20} if filter=='known+unknown' else set()))}
    provider = SimpleNamespace(candidates=lambda _: [10,20,30,40,50],
                               train_positives=lambda: v12_tables['pairs'].iloc[:2], eval_queries=queries)
    assert len(check_loader_parity(bm,provider)['query_counts']) == 6
    provider.eval_queries = lambda split, filter: {100:({30},set())}
    with pytest.raises(ValueError,match='disagree'):
        check_loader_parity(bm,provider)


@pytest.mark.parametrize('problem',['future_known','bad_unknown_id'])
def test_v12_rejects_inconsistent_new_labels(v12_tables,problem):
    if problem == 'future_known':
        v12_tables['primekg_treat_pairs'].loc[0,'drug_index'] = 30
    else:
        v12_tables['pairs'].loc[2,'drug_id'] = 'wrong'
    with pytest.raises(ValueError):
        prepare_v12(**v12_tables, universe='C2', candidate_version='fixture')


def test_v12_tolerates_known_unknown_snapshot_overlap(v12_tables):
    """legacy known snapshot(primekg_treat_pairs)이 v1.2+ 자체 unknown 리뷰와 겹쳐도
    에러가 아니다 — 실제 load_benchmark.py의 _known()과 동일하게 동작시키려는 의도적
    완화(evaluation/benchmark.py, evaluation/filters.py 주석 참고). 겹치는 쌍은
    known/unknown 양쪽에 다 나타나되, ranking 시 drop_duplicates로 걸러진다."""
    v12_tables['primekg_treat_pairs'].loc[0,'drug_index'] = 20
    bm = prepare_v12(**v12_tables, universe='C2', candidate_version='fixture')
    assert ('100','20') in set(bm.known.itertuples(index=False,name=None))
    assert ('100','20') in set(bm.unknown.itertuples(index=False,name=None))


def test_explicit_filter_requirements_and_target_conflicts():
    candidates = pd.DataFrame([('1','2'),('1','3')],columns=PAIR)
    splits = candidates.iloc[[1]].assign(split='test')
    args = dict(split='test', candidate_version='fixture', filter_mode='known+unknown')
    with pytest.raises(ValueError,match='known_pairs required'):
        evaluate(candidates.assign(score=1),candidates,splits,**args)
    with pytest.raises(ValueError,match='unknown_pairs required'):
        evaluate(candidates.assign(score=1),candidates,splits,known_pairs=candidates.iloc[:0],**args)
    with pytest.raises(ValueError,match='target positives'):
        evaluate(candidates.assign(score=1),candidates,splits,known_pairs=candidates.iloc[[1]],unknown_pairs=candidates.iloc[:0],**args)


def test_v12_package_cli_produces_all_filters_and_split_manifest(v12_tables,tmp_path):
    root=tmp_path/'package'; (root/'data').mkdir(parents=True)
    for name,frame in v12_tables.items(): frame.to_parquet(root/'data'/f'{name}.parquet',index=False)
    (root/'stats.json').write_text(json.dumps({'version':'benchmark_v1.2'}))
    bm=prepare_v12(**v12_tables,universe='C2',candidate_version='fixture')
    bm.candidates.assign(score=lambda f: 60-f.drug_id.astype(int)).to_parquet(tmp_path/'scores.parquet',index=False)
    (tmp_path/'config.yaml').write_text(yaml.safe_dump({'run_id':'test_model','model':'rgcn','condition':'N0','seed':0,
        'data_version':'fixture','candidate_version':'fixture','code_hash':'test-code'}))
    assert main(['evaluate-run','--benchmark-dir',str(root),'--scores',str(tmp_path/'scores.parquet'),
                 '--run-config',str(tmp_path/'config.yaml'),'--condition','N0','--score-id-space','index',
                 '--data-kind','fixture','--protocol-profile','all-positive-index','--out-dir',str(tmp_path/'out')])==0
    manifest=json.loads((tmp_path/'out/run_manifest.json').read_text())
    assert len(manifest['summaries'])==6
    for mode in ['known_unknown','known','none']:
        assert (tmp_path/'out'/mode/'test/positive_ranks.parquet').exists()


def test_random_matched_bundle_roundtrip_and_checksum_rejection(tmp_path):
    candidates=pd.DataFrame([('100',str(i)) for i in [10,20,30]],columns=PAIR)
    splits=pd.DataFrame([('100','10','train'),('100','20','validation'),('100','30','test')],columns=PAIR+['split'])
    candidates.to_parquet(tmp_path/'c.parquet'); splits.to_parquet(tmp_path/'s.parquet')
    assert main(['prepare-inputs','--candidates',str(tmp_path/'c.parquet'),'--splits',str(tmp_path/'s.parquet'),
                 '--candidate-version','fixture','--data-version','fixture','--split-mode','random_matched',
                 '--endpoint','any_phase','--data-kind','fixture','--out-dir',str(tmp_path/'inputs')])==0
    candidates.assign(score=[3,2,1]).to_parquet(tmp_path/'scores.parquet')
    (tmp_path/'config.yaml').write_text(yaml.safe_dump({'run_id':'random_model','encoder':'rgcn','seed':0,'condition':'N0',
        'data_version':'fixture','candidate_version':'fixture','code_hash':'test','split_mode':'random_matched'}))
    cmd=['evaluate-run','--prepared-dir',str(tmp_path/'inputs'),'--scores',str(tmp_path/'scores.parquet'),
         '--run-config',str(tmp_path/'config.yaml'),'--condition','N0','--score-id-space','index',
         '--data-kind','fixture','--protocol-profile','all-positive-index','--out-dir',str(tmp_path/'out')]
    assert main(cmd)==0
    summary=json.loads((tmp_path/'out/test/summary.json').read_text())
    assert summary['split_mode']=='random_matched'
    assert summary['macro']['all']['mrr']==1
    (tmp_path/'inputs/splits.parquet').write_bytes(b'corrupt')
    with pytest.raises(SystemExit): main(cmd[:-1]+[str(tmp_path/'broken')])
    assert 'checksum' in (tmp_path/'broken/run_manifest.json').read_text()


def save_run(tmp_path, model='rgcn', condition='N0', seed=0, ranks=(1,2), outside=False):
    candidates=pd.DataFrame([(d,str(i)) for d in ['100','200'] for i in [10,20,30,40]],columns=PAIR)
    splits=pd.DataFrame([('300','10','train'),('100','10','test'),('200','10','test')],columns=PAIR+['split'])
    if outside: splits=pd.concat([splits,pd.DataFrame([('100','99','test')],columns=splits.columns)])
    scores=candidates.assign(score=0.)
    for disease,rank in zip(['100','200'],ranks):
        scores.loc[scores.disease_id.eq(disease),'score']=[4-rank+.1,3,2,1]
    result=evaluate(scores,candidates,splits,split='test',candidate_version='fixture',ks=[1,2,4],protocol_profile='all-positive-index')
    out=tmp_path/f'{model}_{condition}_{seed}';out.mkdir()
    result.per_disease.to_csv(out/'per_disease.csv',index=False)
    result.positive_ranks.to_parquet(out/'positive_ranks.parquet',index=False)
    summary={**result.summary,'run_id':out.name,'model':model,'condition':condition,'seed':seed,
             'status':'completed','data_kind':'fixture','data_version':'fixture', 'evaluator_source_sha256':'test',
             'outputs':{name:{'sha256':file_hash(out/name)} for name in ['per_disease.csv','positive_ranks.parquet']}}
    write_json(out/'summary.json',summary)
    return out/'summary.json',splits.loc[splits.split.eq('train')]


def test_seed_average_precedes_cluster_bootstrap_and_paired_cancels(tmp_path):
    paths=[save_run(tmp_path,seed=s,ranks=(1,2) if s==0 else (2,1))[0] for s in [0,1]]
    paths += [save_run(tmp_path,model='other',seed=s,ranks=(1,2) if s==0 else (2,1))[0] for s in [0,1]]
    rows,contrasts,meta=analyze(paths,n_bootstrap=200)
    view=rows.loc[rows.metric.eq('recall@1')]
    assert view['mean'].eq(.5).all()
    assert view.ci_low.eq(.5).all() and view.ci_high.eq(.5).all()
    assert view.preliminary.all() and all(v==[2] for v in view.missing_seeds)
    values=np.array([[1,1],[0,0],[.2,.2]])
    draws=bootstrap_means(values,n_bootstrap=100)
    assert np.array_equal(draws[:,0],draws[:,1])
    with pytest.raises(ValueError,match='Duplicate'): analyze(paths+[paths[0]],n_bootstrap=100)


def test_condition_contrasts_use_shared_diseases_and_report_interaction(tmp_path):
    paths=[]
    for condition,rank in [('N0',1),('N1',2),('N2',3),('N3',4)]:
        for seed in [0,1,2]: paths.append(save_run(tmp_path,condition=condition,seed=seed,ranks=(rank,rank))[0])
    paths.append(save_run(tmp_path,model='popularity',condition='baseline',ranks=(2,2))[0])
    rows,contrasts,_=analyze(paths,n_bootstrap=100)
    row=contrasts.loc[contrasts.contrast.eq('rgcn/N3-N1') & contrasts.metric.eq('mrr') & contrasts.cohort.eq('all')].iloc[0]
    assert row.difference==pytest.approx(-.25)
    assert row.ci_low==pytest.approx(-.25) and row.ci_high==pytest.approx(-.25)
    assert row.interpretation=='negative' and not row.preliminary
    interaction=contrasts.loc[contrasts.contrast.eq('rgcn/interaction_N3-N2-N1+N0') & contrasts.metric.eq('mrr')].iloc[0]
    assert interaction.difference==pytest.approx(.25-1/3-.5+1)
    out=tmp_path/'report';out.mkdir(); generate_report(paths,out,n_bootstrap=100)
    assert (out/'R5_conditions.csv').exists()
    assert 'fixture' in (out/'report.md').read_text()


def test_statistics_reject_contract_mixing_and_tampered_artifacts(tmp_path):
    first,_=save_run(tmp_path,seed=0)
    second,_=save_run(tmp_path,seed=1)
    summary=json.loads(second.read_text());summary['split_mode']='random_matched';write_json(second,summary)
    with pytest.raises(ValueError,match='identical data'):analyze([first,second],n_bootstrap=100)
    (first.parent/'per_disease.csv').write_text('changed')
    with pytest.raises(ValueError,match='checksum'):analyze([first],n_bootstrap=100)


def test_strata_keep_full_ranks_and_suppress_small_cells(tmp_path):
    path,train=save_run(tmp_path,ranks=(3,3),outside=True)
    train_path=tmp_path/'train.parquet';train.to_parquet(train_path,index=False)
    frame,_,rules=stratified_diseases(path,train,n_bins=2)
    # Drug 10 is the sole member with targets in its popularity cell, but rank remains 3.
    reachable=frame.loc[frame.drug_bin.ne('cold')]
    assert reachable['mrr'].eq(1/3).all()
    assert reachable['recall@1'].eq(0).all()
    assert frame.loc[frame.drug_bin.eq('cold'),'mrr'].eq(0).all()  # outside positive
    assert set(frame.genetic_evidence)=={'all'}
    out=tmp_path/'strata';out.mkdir()
    result=write_strata(path,train_path,out,n_bins=2,min_diseases=3,n_bootstrap=100)
    assert result.suppressed.all() and result['mean'].isna().all()
    assert list(out.glob('heatmap_*.svg'))
    with pytest.raises(ValueError,match='exactly match'):
        stratified_diseases(path,train.iloc[:0])
    tags=pd.DataFrame([('100','10','present')],columns=PAIR+['genetic_evidence'])
    tagged,_,_=stratified_diseases(path,train,tags=tags)
    assert set(tagged.genetic_evidence)=={'all','present','missing'}


def test_incomplete_seed_pairing_and_deterministic_declaration_fail(tmp_path):
    first=save_run(tmp_path,condition='N0',seed=0)[0]
    second=save_run(tmp_path,condition='N1',seed=1)[0]
    with pytest.raises(ValueError,match='matching training seed sets'):
        analyze([first,second],n_bootstrap=100)
    a=save_run(tmp_path,model='popularity',condition='baseline',seed=0,ranks=(1,1))[0]
    b=save_run(tmp_path,model='popularity',condition='baseline',seed=1,ranks=(2,2))[0]
    with pytest.raises(ValueError,match='deterministic model changes'):
        analyze([a,b],n_bootstrap=100)


def test_genetic_tags_do_not_coerce_proxy_scores_to_evidence(tmp_path):
    path,train=save_run(tmp_path)
    tags=pd.DataFrame([('100','10',.9)],columns=PAIR+['genetic_evidence'])
    with pytest.raises(ValueError,match='present, absent or missing'):
        stratified_diseases(path,train,tags=tags)


# Reuse the real-schema fixture to exercise batch recovery through the public CLI.
from test_evaluation_benchmark import native_tables, export_command


def test_batch_records_failure_and_continues_to_next_run(export_command,tmp_path):
    good=export_command[1:]
    bad=good.copy(); bad[bad.index('--condition')+1]='N3'
    manifest=tmp_path/'batch.yaml';manifest.write_text(yaml.safe_dump([bad,good]))
    out=tmp_path/'batch'
    with pytest.raises(SystemExit):
        main(['evaluate-batch','--manifest',str(manifest),'--out-dir',str(out)])
    record=json.loads((out/'batch_manifest.json').read_text())
    assert [r['status'] for r in record['runs']]==['failed','completed']
    assert len(record['summaries'])==2
    assert (tmp_path/'result/test/summary.json').exists()
