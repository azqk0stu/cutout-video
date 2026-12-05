import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('speakers',Path(__file__).resolve().parents[1]/'scripts/speakers.py')
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class SpeakerTests(unittest.TestCase):
    def test_stable_labels_and_original_preserved(self):
        segments=[dict(start=i,end=i+1,text='会話',speaker='') for i in range(4)]
        result=module.labels_to_segments(segments,[7,3,7,3])
        self.assertEqual([s['speaker'] for s in result],['話者1','話者2','話者1','話者2'])
        self.assertEqual(segments[0]['speaker'],'')
        with self.assertRaises(ValueError):module.labels_to_segments(segments,[1])

    def test_unknown_count_clusters_similar_voices(self):
        labels=module.cluster_speakers([[1.,0.],[.99,.01],[0.,1.],[.01,.99]],0)
        self.assertEqual(labels[0],labels[1])
        self.assertEqual(labels[2],labels[3])
        self.assertNotEqual(labels[0],labels[2])
        self.assertEqual(module.cluster_speakers([[1.,0.]],0),[0])
        self.assertEqual(len(set(module.cluster_speakers([[1.,0.],[.99,.01]],0))),1)
        self.assertEqual(len(set(module.cluster_speakers([[1.,0.],[0.,1.]],1))),1)

    def test_review_flags_short_ambiguous_and_singleton_without_probabilities(self):
        segments=[dict(start=i*3,end=i*3+2,text='会話',speaker='') for i in range(4)]
        vectors=[[1.,0.],[.99,.01],[0.,1.],[.01,.99]]
        result=module.annotate_speaker_review(segments,[0,0,1,1],vectors)
        self.assertFalse(any(s['speaker_review']['needs_review'] for s in result))
        segments[0]['end']=.4
        result=module.annotate_speaker_review(segments,[0,0,1,1],vectors)
        self.assertTrue(result[0]['speaker_review']['needs_review'])
        ambiguous=module.annotate_speaker_review(segments,[0,0,1,1],[[1.,0.]]*4)
        self.assertTrue(all(s['speaker_review']['needs_review'] for s in ambiguous))
        specified=module.annotate_speaker_review(segments,[0]*4)
        self.assertTrue(specified[0]['speaker_review']['needs_review'])
        self.assertNotIn('confidence',specified[0])
        single=module.annotate_speaker_review(segments[:1],[0],[[1.,0.]])
        self.assertTrue(single[0]['speaker_review']['needs_review'])
        self.assertNotIn('speaker_review',segments[0])
