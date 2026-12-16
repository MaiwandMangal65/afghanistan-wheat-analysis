"""Targeted numerical and output checks for Phase 9; no datasets are edited."""

import hashlib
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd
from PIL import Image
from scipy import stats

import exploratory_analysis as eda
import statistical_analysis as analysis


def scalar_hac(years, y, x=None, lag=3):
    """Independent scalar calculation, using residualized x for a year-adjusted slope."""
    t = years-years.mean()
    if x is None:
        z = t
        outcome = y-y.mean()
        k = 2
    else:
        z = x-x.mean()-t*(math.fsum(t*(x-x.mean()))/math.fsum(t*t))
        outcome = y-y.mean()-t*(math.fsum(t*(y-y.mean()))/math.fsum(t*t))
        k = 3
    slope = math.fsum(z*outcome)/math.fsum(z*z)
    residual = outcome-slope*z
    score = z*residual
    meat = math.fsum(score*score)
    for i in range(len(years)):
        for j in range(i):
            distance = int(years[i]-years[j])
            if 1 <= distance <= lag:
                meat += 2*(1-distance/(lag+1))*score[i]*score[j]
    se = math.sqrt(meat/math.fsum(z*z)**2 * len(y)/(len(y)-k))
    return slope, se


class StatisticalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = analysis.read_data()
        cls.years = cls.data.year.to_numpy(dtype=float)
        cls.y = cls.data.yield_kg_ha.to_numpy()

    def test_complete_harvest_years(self):
        self.assertEqual(self.data.year.tolist(), list(range(1991,2025)))
        self.assertEqual(len(self.data),34)
        self.assertFalse(self.data.isna().any().any())
        self.assertTrue(np.isfinite(self.data[analysis.VARIABLES].to_numpy()).all())

    def test_known_correlations_and_ties(self):
        x=np.array([1.,2.,2.,4.,6.]);y=np.array([8.,5.,5.,2.,1.])
        self.assertAlmostEqual(analysis.correlation_axis(x,y), stats.pearsonr(x,y).statistic,14)
        self.assertAlmostEqual(analysis.spearman_stat(x,y), -1.,14)
        self.assertAlmostEqual(analysis.correlation_axis(x,x),1.,14)
        self.assertAlmostEqual(analysis.correlation_axis(x,-x),-1.,14)

    def test_vectorized_correlations(self):
        x=np.array([[1.,3.,2.,9.],[5.,4.,7.,1.]])
        y=np.array([[2.,1.,4.,6.],[3.,8.,2.,9.]])
        for i,value in enumerate(analysis.correlation_axis(x,y)):
            self.assertAlmostEqual(value,stats.pearsonr(x[i],y[i]).statistic,14)

    def test_holm_known_example_order_and_ties(self):
        np.testing.assert_allclose(analysis.holm([.04,.001,.03,.2]),[.09,.004,.09,.2])
        np.testing.assert_allclose(analysis.holm([.01,.01,1.,0.]),[.03,.03,1.,0.])

    def test_holm_invalid_pvalues(self):
        for p in [[-.1],[1.1],[float("nan")],[float("inf")]]:
            with self.subTest(p=p),self.assertRaises(ValueError):analysis.holm(p)

    def test_holm_primary_secondary_separation(self):
        table=pd.DataFrame({"feature":[analysis.FEATURES[0],analysis.FEATURES[1],analysis.FEATURES[2]],"p":[.01,.04,.02]})
        actual=analysis.add_family_corrections(table,primary_split=True)
        np.testing.assert_allclose(actual.p_holm_family,[.02,.04,.02])
        np.testing.assert_allclose(actual.p_holm_global,[.03,.04,.04])

    def test_residuals_orthogonal_to_year_and_intercept(self):
        residual=analysis.residual_axis(self.y,self.years)
        self.assertAlmostEqual(residual.sum(),0.,9)
        self.assertAlmostEqual(np.dot(residual,self.years-self.years.mean()),0.,8)
        design=np.column_stack([np.ones(34),self.years-self.years.mean()])
        np.testing.assert_allclose(residual,self.y-design@np.linalg.lstsq(design,self.y,rcond=None)[0],atol=1e-10)

    def test_partial_correlations_inverse_matrix(self):
        for feature in analysis.FEATURES:
            x=self.data[feature].to_numpy()
            for ranked in [False,True]:
                a,b,t=(stats.rankdata(x),stats.rankdata(self.y),stats.rankdata(self.years)) if ranked else (x,self.y,self.years)
                inverse=np.linalg.inv(np.corrcoef([a,b,t]))
                expected=-inverse[0,1]/np.sqrt(inverse[0,0]*inverse[1,1])
                actual=analysis.partial_rank_stat(x,self.y,self.years) if ranked else analysis.correlation_axis(analysis.residual_axis(x,t),analysis.residual_axis(self.y,t))
                self.assertAlmostEqual(actual,expected,12)

    def test_rank_before_and_after_detrending_are_different(self):
        x=self.data.spring_temp_c.to_numpy()
        partial=analysis.partial_rank_stat(x,self.y,self.years)
        detrended=analysis.detrended_rank_stat(x,self.y,self.years)
        self.assertGreater(abs(partial-detrended),.001)

    def test_fisher_interval_against_scipy(self):
        for feature in analysis.FEATURES:
            result=stats.pearsonr(self.data[feature],self.y)
            np.testing.assert_allclose(analysis.fisher_interval(result.statistic,34),result.confidence_interval(.95),atol=1e-14)

    def test_partial_fisher_interval_and_p_calibration(self):
        low,high=analysis.fisher_interval(.4,34,controls=1)
        delta=stats.norm.ppf(.975)/math.sqrt(30)
        np.testing.assert_allclose([low,high],np.tanh([np.arctanh(.4)-delta,np.arctanh(.4)+delta]))
        self.assertAlmostEqual(analysis.correlation_p(.4,31),2*stats.t.sf(math.sqrt(31*.4**2/(1-.4**2)),31),14)

    def test_hac_trend_independent_scalar_all_series(self):
        for variable in analysis.VARIABLES:
            y=self.data[variable].to_numpy()
            fit=analysis.hac_fit(self.years,y)
            slope,se=scalar_hac(self.years,y)
            self.assertAlmostEqual(fit["coefficient"],slope,9)
            self.assertAlmostEqual(fit["se"],se,9)
            self.assertAlmostEqual(slope,stats.linregress(self.years,y).slope,9)

    def test_hac_adjusted_independent_scalar_all_features(self):
        for feature in analysis.FEATURES:
            x=self.data[feature].to_numpy()
            fit=analysis.hac_fit(self.years,self.y,predictor=x)
            slope,se=scalar_hac(self.years,self.y,x)
            self.assertAlmostEqual(fit["coefficient"],slope,9)
            self.assertAlmostEqual(fit["se"],se,9)
            critical=stats.t.ppf(.975,31)
            np.testing.assert_allclose([fit["ci_low"],fit["ci_high"]],[slope-critical*se,slope+critical*se],atol=1e-9)

    def test_hac_uses_actual_calendar_gaps(self):
        subset=self.data.loc[self.data.yield_flag=="A"]
        t=subset.year.to_numpy(dtype=float);y=subset.yield_kg_ha.to_numpy();x=subset.winter_precip_mm.to_numpy()
        for predictor in [None,x]:
            fit=analysis.hac_fit(t,y,predictor=predictor)
            beta,se=scalar_hac(t,y,predictor)
            self.assertAlmostEqual(fit["coefficient"],beta,9)
            self.assertAlmostEqual(fit["se"],se,9)
        compressed=analysis.hac_fit(np.arange(len(t)),y)
        self.assertGreater(abs(compressed["coefficient"]-analysis.hac_fit(t,y)["coefficient"]),.1)

    def test_hac_zero_lag_heteroskedastic_covariance(self):
        beta,se=scalar_hac(self.years,self.y,lag=0)
        fit=analysis.hac_fit(self.years,self.y,lag=0)
        self.assertAlmostEqual(fit["coefficient"],beta,9)
        self.assertAlmostEqual(fit["se"],se,9)

    def test_hac_rejects_invalid_inputs(self):
        for t,y,x in [(np.array([1.,1.,2.]),np.array([1.,2.,3.]),None),
                      (self.years,self.y,np.ones(34)),
                      (self.years,np.full(34,np.nan),None)]:
            with self.subTest(),self.assertRaises(ValueError):analysis.hac_fit(t,y,x)

    def test_data_validation_rejects_corrupted_copies(self):
        # Test copies live in a temporary folder, never under data/.
        for problem in ["missing_year","duplicate_year","nan","infinity","sentinel","negative_precip","wrong_unit"]:
            copy=self.data.copy()
            if problem=="missing_year":copy=copy.iloc[1:]
            elif problem=="duplicate_year":copy.loc[0,"year"]=1992
            elif problem=="nan":copy.loc[0,"winter_temp_c"]=np.nan
            elif problem=="infinity":copy.loc[0,"yield_kg_ha"]=np.inf
            elif problem=="sentinel":copy.loc[0,"winter_temp_c"]=-999
            elif problem=="negative_precip":copy.loc[0,"winter_precip_mm"]=-1
            else:copy.loc[0,"yield_unit"]="wrong"
            with tempfile.TemporaryDirectory() as folder:
                path=Path(folder)/"invalid.csv";copy.to_csv(path,index=False)
                with patch.object(eda,"INPUT",path),self.subTest(problem=problem),self.assertRaises(ValueError):analysis.read_data()

    def test_bca_interval_repeatability(self):
        x=self.data.winter_precip_mm.to_numpy()
        with patch.object(analysis,"RESAMPLES",399):
            a=analysis.bca_interval((x,self.y),analysis.spearman_stat,"test")
            b=analysis.bca_interval((x,self.y),analysis.spearman_stat,"test")
        self.assertEqual(a,b)
        self.assertTrue(-1<=a[0]<a[1]<=1)

    def test_permutation_p_independent_loop(self):
        with patch.object(analysis,"RESAMPLES",199),patch.object(analysis,"PERMUTATIONS",499):
            result=analysis.raw_correlations(self.data,"test")
        permutations=analysis.seeded_rng("permutations:test").permuted(np.broadcast_to(np.arange(34),(499,34)),axis=1)
        x=self.data.winter_precip_mm.to_numpy()
        observed=stats.spearmanr(x,self.y).statistic
        null=[stats.spearmanr(x,self.y[index]).statistic for index in permutations]
        expected=(1+sum(abs(value)>=abs(observed)-1e-14 for value in null))/500
        actual=result.loc[(result.feature=="winter_precip_mm") & (result.method=="Spearman"),"p"].iloc[0]
        self.assertEqual(expected,actual)

    def test_block_bootstrap_repeatability(self):
        with patch.object(analysis,"RESAMPLES",199):
            a=analysis.block_intervals(self.data);b=analysis.block_intervals(self.data)
        pd.testing.assert_frame_equal(a,b)
        self.assertEqual(len(a),16)
        self.assertEqual(set(a.block_length),{3,5})
        self.assertTrue((a.pearson_ci_low<=a.pearson_ci_high).all())

    def test_acf_and_ljung_box_independent_formula(self):
        table=analysis.autocorrelation_table(self.data)
        for _,row in table.iterrows():
            v=self.data[row.variable].to_numpy(dtype=float)
            if row.form=="detrended":
                fit=stats.linregress(self.years,v);v=v-(fit.intercept+fit.slope*self.years)
            v=v-v.mean();sequence=np.correlate(v,v,mode="full")[33:]/np.dot(v,v)
            np.testing.assert_allclose([row.acf1,row.acf2,row.acf3],sequence[1:4],atol=1e-12)
            q=34*36*sum(sequence[k]**2/(34-k) for k in range(1,4))
            self.assertAlmostEqual(row.ljung_box_q3,q,9)

    def test_result_shapes_finite_values_and_probability_bounds(self):
        expected={"raw_correlations":16,"partial_correlations":16,"detrended_correlations":8,
                  "trends":9,"trend_lag_sensitivity":27,"autocorrelation":18,
                  "detrended_block_intervals":16,"year_adjusted_hac":8,
                  "sensitivity_correlations":64,"sensitivity_year_adjusted_hac":32}
        for name,count in expected.items():
            frame=pd.read_csv(analysis.TABLES/f"{name}.csv")
            self.assertEqual(len(frame),count)
            self.assertFalse(frame.isna().any().any())
            self.assertTrue(np.isfinite(frame.select_dtypes(include="number").to_numpy()).all())
            for col in [c for c in frame if c=="p" or c.startswith("p_")]:
                self.assertTrue(frame[col].between(0,1).all())
            if "ci_low" in frame:self.assertTrue((frame.ci_low<=frame.ci_high).all())

    def test_sensitivity_sample_sizes_and_flags(self):
        expected={"without_2020":33,"without_1992":33,"without_2024":33,"official_yield_only":28}
        for name in ["sensitivity_correlations","sensitivity_year_adjusted_hac"]:
            frame=pd.read_csv(analysis.TABLES/f"{name}.csv")
            for scenario,n in expected.items():self.assertEqual(frame.loc[frame.scenario==scenario,"n"].unique().tolist(),[n])
        self.assertEqual(self.data.yield_flag.value_counts().to_dict(),{"A":28,"E":5,"X":1})

    def test_heatmap_matrix_properties(self):
        for method in ["pearson","spearman"]:
            matrix=self.data[analysis.VARIABLES].corr(method=method).to_numpy()
            np.testing.assert_allclose(matrix,matrix.T,atol=1e-14)
            np.testing.assert_allclose(np.diag(matrix),1.,atol=1e-14)
            self.assertTrue((abs(matrix)<=1+1e-14).all())

    def test_all_six_pngs_readable_at_300_dpi(self):
        files=list(analysis.FIGURES.glob("*.png"))
        self.assertEqual(len(files),6)
        for path in files:
            with Image.open(path) as image:image.verify()
            with Image.open(path) as image:
                self.assertTrue(all(abs(value-300)<.1 for value in image.info["dpi"]))
                self.assertGreaterEqual(min(image.size),1800)

    def test_all_protected_hashes_match_run_metadata(self):
        metadata=json.loads((analysis.TABLES/"run_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(len(metadata["input_hashes"]),12)
        self.assertEqual(analysis.dataset_hashes(),metadata["input_hashes"])


if __name__=="__main__":
    before=analysis.dataset_hashes()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(StatisticalTests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    analysis.verify_datasets(before)
    record={"successful":result.wasSuccessful(),"tests_run":result.testsRun,
            "failures":len(result.failures),"errors":len(result.errors),
            "input_hashes":before,
            "output_table_hashes":{path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(analysis.TABLES.glob("*.csv"))},
            "script_sha256":hashlib.sha256((analysis.ROOT/"statistical_analysis.py").read_bytes()).hexdigest(),
            "test_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (analysis.TABLES/"test_results.json").write_text(json.dumps(record,indent=2),encoding="utf-8")
    raise SystemExit(0 if result.wasSuccessful() else 1)
