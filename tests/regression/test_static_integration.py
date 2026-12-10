"""Exercise the public export and verification routes with real files."""
import copy
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
from doctor import find_blender
from export_gia import (_w_bytes, _w_str, _w_varint, decode_gia_bytes, export_request_to_gia, normalize_input_document,
                        pack_standalone_into_hosts, verify_gia_against_input)


class ExportIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.request = {'entities': [{
            'entity_id': 123, 'prefab_id': 10009001, 'name': 'static integration',
            'position': {'x': 1.25, 'y': -4, 'z': 3},
            'rotation': {'x': 10, 'y': 20, 'z': 30},
            'scale': {'x': 1.1, 'y': .8, 'z': 2},
            'appearance': {'custom_color_enabled': True, 'color_argb': 0xb9823117,
                           'color_rgb': 0x123456, 'opacity': 44.25, 'blend_mode': 6701},
        }]}
        self.req_path = self.root / 'scene.request'
        self.req_path.write_text(json.dumps(self.request), encoding='utf-8')

    def compare_gia(self, path, *options):
        return subprocess.run([sys.executable, "-B", str(SCRIPTS / 'export_gia.py'), '--verify', str(path),
                               '--compare', str(self.req_path), *options], capture_output=True, encoding='utf-8',
                              env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})

    def write_preserving_reference(self, document, source, label):
        reference = self.root / f'{label}.request'
        reference.write_text(json.dumps(document), encoding='utf-8')
        report = self.root / f'{label}.json'
        report.write_text(json.dumps({'request_sha256': hashlib.sha256(reference.read_bytes()).hexdigest(),
                                      'gia_sha256': hashlib.sha256(source.read_bytes()).hexdigest()}), encoding='utf-8')
        return reference, report

    def test_default_static_and_grouped_compatibility(self):
        for backend, primary, decorations in [('static', 1, 0), ('grouped', 1, 1)]:
            out = self.root / f'{backend}.gia'
            kwargs = {} if backend == 'static' else {'backend': backend}
            result = export_request_to_gia(self.request, out, **kwargs)
            self.assertTrue(result['verification']['passed'])
            self.assertEqual((result['verification']['primary_count'], result['verification']['decoration_count']),
                             (primary, decorations))
            proc = subprocess.run([sys.executable, "-B", str(SCRIPTS / 'export_gia.py'), '--verify', str(out),
                                   '--compare', str(self.req_path)], capture_output=True, text=True, check=True)
            self.assertTrue(json.loads(proc.stdout)['verification']['passed'])
        inspection = subprocess.run([sys.executable, "-B", str(SCRIPTS / 'export_gia.py'), '--verify',
                                     str(self.root / 'static.gia')], capture_output=True, text=True, check=True)
        result = json.loads(inspection.stdout)
        self.assertTrue(result['independent_static'])
        self.assertEqual(result['source_path'], 'generated\\static.gia')

    def test_legacy_independent_entities_have_a_matching_verifier(self):
        output = self.root / 'legacy-independent.gia'
        export_request_to_gia(self.request, output, backend='legacy', pack_decorations=False)
        comparison = self.compare_gia(output)
        self.assertEqual(comparison.returncode, 0, comparison.stdout + comparison.stderr)
        self.assertTrue(json.loads(comparison.stdout)['verification']['passed'])

    def test_comparison_rejects_non_finite_wire_transforms(self):
        for backend in ('grouped', 'legacy'):
            with self.subTest(backend=backend):
                output = self.root / f'{backend}.gia'
                export_request_to_gia(self.request, output, backend=backend)
                blob = output.read_bytes()
                original = struct.pack('<f', self.request['entities'][0]['position']['x'])
                self.assertEqual(blob.count(original), 1)
                output.write_bytes(blob.replace(original, struct.pack('<f', float('nan'))))
                comparison = self.compare_gia(output)
                self.assertEqual(comparison.returncode, 1, comparison.stdout + comparison.stderr)
                self.assertIn('Non-finite transform', comparison.stderr)

    def test_comparison_rejects_a_duplicate_in_place_of_a_distinct_entity(self):
        first = self.request['entities'][0]
        document = {'entities': [first, {**first, 'entity_id': 124, 'name': 'second part'}]}
        for backend in ('static', 'grouped', 'legacy'):
            with self.subTest(backend=backend):
                output = self.root / f'{backend}.gia'
                export_request_to_gia(document, output, backend=backend)
                decoded = decode_gia_bytes(output.read_bytes())['entities']
                decoded[-1] = decoded[-2]
                self.req_path.write_text(json.dumps({'entities': decoded}), encoding='utf-8')
                comparison = self.compare_gia(output)
                self.assertEqual(comparison.returncode, 1, comparison.stdout + comparison.stderr)
                self.assertIn('Duplicate entity_id', ' '.join(json.loads(comparison.stdout)['verification']['errors']))

    def test_offline_export_rejects_an_addon_mode_argument(self):
        output = self.root / 'offline.gia'
        result = subprocess.run([sys.executable, '-B', str(SCRIPTS / 'export_gia.py'),
                                 '--request', str(self.req_path), '--out', str(output), '--export-mode', 'classic'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('--export-mode requires --blend --plugin-extract', result.stderr)
        self.assertFalse(output.exists())

    def test_static_rejects_unsupported_data_without_writing(self):
        for key in ('environments', 'lights', 'terrains'):
            request = copy.deepcopy(self.request)
            request[key] = [{'id': 1}]
            out = self.root / f'{key}.gia'
            with self.assertRaisesRegex(ValueError, key):
                export_request_to_gia(request, out)
            self.assertFalse(out.exists())
        for key, value in [('gia_parent_id', 10), ('unit', {'is_static': False})]:
            request = copy.deepcopy(self.request)
            request['entities'][0][key] = value
            with self.assertRaises(ValueError):
                export_request_to_gia(request, self.root / 'unsupported.gia')
        with self.assertRaisesRegex(ValueError, 'requires'):
            export_request_to_gia(self.request, self.root / 'packed.gia', pack_decorations=True)

    def test_legacy_rejects_scene_records_instead_of_dropping_them(self):
        for key in ('environments', 'lights', 'terrains'):
            with self.subTest(key=key):
                output = self.root / f'legacy-{key}.gia'
                document = {**self.request, key: [{'id': 1}]}
                with self.assertRaisesRegex(ValueError, key):
                    export_request_to_gia(document, output, backend='legacy')
                self.assertFalse(output.exists())

    def test_malformed_supplied_transforms_are_rejected(self):
        for field, value in [('scale', [2, 3]), ('rotation', '90'), ('position', None),
                             ('scale', {'y': float('inf')})]:
            with self.subTest(field=field, value=value):
                request = copy.deepcopy(self.request)
                request['entities'][0][field] = value
                out = self.root / 'invalid-transform.gia'
                with self.assertRaisesRegex(ValueError, field):
                    export_request_to_gia(request, out)
                self.assertFalse(out.exists())
        with self.assertRaisesRegex(ValueError, 'rotation'):
            normalize_input_document({'components': [{'shape': 'box', 'rot': '90'}]})

    def test_legacy_vector_forms_and_omitted_transforms_still_export(self):
        request = {'entities': [{'prefab_id': 10009001, 'position': [1, 2, '3'], 'scale': {'x': 2}}]}
        component = {'components': [{'shape': 'box', 'pos': (1, 2, '3'), 'scale': {'x': 2}}]}
        for doc in (request, component):
            with self.subTest(doc=doc):
                out = self.root / 'legacy-vector-forms.gia'
                result = export_request_to_gia(doc, out)
                self.assertTrue(result['verification']['passed'])
                [actual] = decode_gia_bytes(out.read_bytes())['entities']
                self.assertEqual(actual['position'], {'x': 1, 'y': 2, 'z': 3})
                self.assertEqual(actual['rotation'], {'x': 0, 'y': 0, 'z': 0})
                self.assertEqual(actual['scale'], {'x': 2, 'y': 1, 'z': 1})

    def test_independent_color_fields(self):
        cases = [
            ({'color_argb': 0x80FF0000}, 0x80FF0000, 0xFF0000),
            ({'color_rgb': 0x112233}, 0xFF112233, 0x112233),
            ({'color_argb': 0, 'color_rgb': 0x010203}, 0, 0x010203),
            ({'color': '#FF000080'}, 0x80FF0000, 0xFF0000),
        ]
        out = self.root / 'color.gia'
        for fields, argb, rgb in cases:
            with self.subTest(fields=fields):
                self.request['entities'][0]['appearance'] = {
                    'custom_color_enabled': True, 'opacity': 25, **fields,
                }
                export_request_to_gia(self.request, out)
                actual = decode_gia_bytes(out.read_bytes())['entities'][0]['appearance']
                self.assertEqual((actual['color_argb'], actual['color_rgb'], actual['opacity']),
                                 (argb, rgb, 25))
                component = {'shape': 'box', 'opacity': 25, **fields}
                export_request_to_gia({'components': [component]}, out)
                component_app = decode_gia_bytes(out.read_bytes())['entities'][0]['appearance']
                self.assertEqual(component_app, actual)

    def test_grouped_fields_survive_and_compare(self):
        host = {'entity_id': 17, 'prefab_id': 10005018, 'name': 'host',
                'shell_id': 2222, 'variant': 5, 'unit': {'is_static': False}}
        child = self.request['entities'][0]
        child.update(gia_parent_id=17, collision={'is_active': True, 'penetrable': False},
                     display={'display_type': 2})
        doc = {'entities': [host, child]}
        out = self.root / 'group.gia'
        export_request_to_gia(doc, out, backend='grouped')
        data = out.read_bytes()
        actual_host, actual_child = decode_gia_bytes(data)['entities']
        self.assertEqual((actual_host['shell_id'], actual_host['variant'], actual_host['unit']),
                         (2222, 5, {'is_static': False}))
        self.assertEqual(actual_child['display'], {'display_type': 2})
        self.assertEqual(actual_child['collision'], {'is_active': True, 'penetrable': False})
        changes = [(0, 'shell_id', 1402), (0, 'variant', 0), (0, 'unit', {'is_static': True}),
                   (1, 'collision', {'is_active': False, 'penetrable': True}),
                   (1, 'visibility', {'model_visible': False}), (1, 'display', {'display_type': 0})]
        for index, field, changed in changes:
            with self.subTest(field=field):
                expected = normalize_input_document(doc)[0]
                expected[index][field] = changed
                result = verify_gia_against_input(expected, data)
                self.assertFalse(result['passed'])
                self.assertIn(field, ' '.join(result['errors']))
        child['collision'] = {'is_active': False, 'penetrable': True}
        self.req_path.write_text(json.dumps(doc), encoding='utf-8')
        proc = subprocess.run([sys.executable, "-B", str(SCRIPTS / 'export_gia.py'), '--verify', str(out),
                               '--compare', str(self.req_path)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)
        self.assertIn('collision', ' '.join(json.loads(proc.stdout)['verification']['errors']))

    def test_explicit_empty_host_stays_a_root(self):
        doc = {'entities': [{'prefab_id': 10005018, 'name': 'empty host', 'variant': 3}]}
        out = self.root / 'empty-host.gia'
        export_request_to_gia(doc, out, backend='grouped')
        [actual] = decode_gia_bytes(out.read_bytes())['entities']
        self.assertIsNone(actual['gia_parent_id'])
        self.assertEqual(actual['variant'], 3)

    def test_grouped_rejects_nonpositive_host_scale_and_out_of_range_opacity(self):
        entities, _ = normalize_input_document(self.request)
        document = {'entities': pack_standalone_into_hosts(entities)}
        output = self.root / 'grouped.gia'
        for index, group, key, value, message in (
            (0, 'scale', 'x', -1, 'positive scale'),
            (1, 'appearance', 'opacity', 101, 'Opacity'),
        ):
            with self.subTest(group=group):
                invalid = copy.deepcopy(document)
                invalid['entities'][index][group][key] = value
                with self.assertRaisesRegex(ValueError, message):
                    export_request_to_gia(invalid, output, backend='grouped')
                self.assertFalse(output.exists())

    def test_grouped_cli_compare_reuses_nondefault_packing(self):
        first = self.request['entities'][0]
        self.request['entities'] = [
            {'entity_id': 10, 'prefab_id': 10005018, 'name': 'existing host A'},
            {'entity_id': 11, 'prefab_id': 10005018, 'name': 'existing host B'},
            {**first, 'entity_id': 12, 'name': 'existing decoration B', 'gia_parent_id': 11},
            {**first, 'entity_id': 13, 'name': 'existing decoration A', 'gia_parent_id': 10},
            first,
            {**first, 'entity_id': 124, 'name': 'second loose part'},
        ]
        self.req_path.write_text(json.dumps(self.request), encoding='utf-8')
        for option, value, count in [('--host-prefix', 'Section', 3), ('--max-per-parent', '1', 4)]:
            with self.subTest(option=option):
                out = self.root / 'nondefault-packing.gia'
                subprocess.run([sys.executable, "-B", str(SCRIPTS / 'export_gia.py'), '--request', str(self.req_path),
                                '--out', str(out), '--backend', 'grouped', option, value],
                               capture_output=True, check=True)
                self.assertEqual(self.compare_gia(out).returncode, 1)
                result = self.compare_gia(out, option, value)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                verification = json.loads(result.stdout)['verification']
                self.assertTrue(verification['passed'])
                self.assertEqual(verification['primary_count'], count)

    def test_grouped_refuses_unrepresentable_decoration_fields(self):
        out = self.root / 'group.gia'
        export_request_to_gia(self.request, out, backend='grouped')
        baseline = out.read_bytes()
        for field, changed in [('shell_id', 2222), ('variant', 1), ('unit', {'is_static': False})]:
            with self.subTest(field=field):
                document = copy.deepcopy(self.request)
                document['entities'][0][field] = changed
                with self.assertRaisesRegex(ValueError, 'Decoration'):
                    export_request_to_gia(document, out, backend='grouped')
                self.assertEqual(out.read_bytes(), baseline)
                expected = normalize_input_document(document)[0]
                self.assertFalse(verify_gia_against_input(expected, baseline)['passed'])

    def test_static_compare_rejects_omitted_environment(self):
        out = self.root / 'static.gia'
        export_request_to_gia(self.request, out)
        self.request['environments'] = [{'id': 1}]
        self.req_path.write_text(json.dumps(self.request), encoding='utf-8')
        proc = subprocess.run([sys.executable, "-B", str(SCRIPTS / 'export_gia.py'), '--verify', str(out),
                               '--compare', str(self.req_path)], capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('environments', proc.stderr)

    def test_grouped_cli_compare_rejects_missing_or_unsupported_scene_records(self):
        out = self.root / 'grouped.gia'
        export_request_to_gia(self.request, out, backend='grouped')
        for key in ('environments', 'lights', 'terrains'):
            with self.subTest(key=key):
                self.req_path.write_text(json.dumps({**self.request, key: [{'id': 42}]}), encoding='utf-8')
                result = self.compare_gia(out)
                self.assertEqual(result.returncode, 1)
                self.assertIn(key, result.stderr)

    def test_grouped_cli_compare_checks_environment_against_matching_baseline(self):
        source = self.root / 'environment-source.gia'
        export_request_to_gia(self.request, source, backend='grouped')
        blob = source.read_bytes()
        environment = _w_bytes(1, _w_bytes(1, _w_varint(4, 42)) + _w_str(3, 'Environment_A') + _w_varint(5, 49))
        payload = blob[20:-4] + environment
        source.write_bytes(struct.pack('>I', len(payload) + 20) + blob[4:16]
                           + struct.pack('>I', len(payload)) + payload + blob[-4:])
        document = {**self.request, 'environments': [{'id': 42}]}
        reference = self.root / 'environment-reference.request'
        reference.write_text(json.dumps(document), encoding='utf-8')
        report = self.root / 'environment-baseline.json'
        report.write_text(json.dumps({'request_sha256': hashlib.sha256(reference.read_bytes()).hexdigest(),
                                      'gia_sha256': hashlib.sha256(source.read_bytes()).hexdigest()}), encoding='utf-8')
        out = self.root / 'grouped-environment.gia'
        export_request_to_gia(document, out, backend='grouped', env_source=source,
                              env_reference=reference, baseline_report=report)

        result = self.compare_gia(out)
        self.assertEqual(result.returncode, 1)
        self.assertIn('the input contains 0', result.stderr)
        self.req_path.write_text(json.dumps(document), encoding='utf-8')
        result = self.compare_gia(out)
        self.assertEqual(result.returncode, 1)
        self.assertIn('baseline report', result.stderr)

        options = ('--environment-source', str(source), '--environment-reference', str(reference),
                   '--baseline-report', str(report))
        result = self.compare_gia(out, *options)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        verification = json.loads(result.stdout)['verification']
        self.assertTrue(verification['passed'])
        self.assertEqual(verification['environment_count'], 1)

        out.write_bytes(out.read_bytes().replace(b'Environment_A', b'Environment_B'))
        result = self.compare_gia(out, *options)
        self.assertEqual(result.returncode, 1)
        self.assertIn('records differ', result.stderr)

    def test_existing_grouped_baseline_preserving_route(self):
        grouped_doc = {'entities': pack_standalone_into_hosts(normalize_input_document(self.request)[0])}
        source = self.root / 'source.gia'
        export_request_to_gia(grouped_doc, source, backend='grouped')
        reference, report = self.write_preserving_reference(grouped_doc, source, 'baseline')
        updated = self.root / 'updated.gia'
        result = export_request_to_gia(grouped_doc, updated, source_gia=source,
                                       env_reference=reference, baseline_report=report)
        self.assertEqual(result['backend'], 'preserving')
        self.assertTrue(result['verification']['passed'])
        self.assertEqual(updated.read_bytes(), source.read_bytes())

    def test_preserving_rejects_baseline_request_mismatches_even_with_matching_hashes(self):
        source = self.root / 'source.gia'
        export_request_to_gia(self.request, source)
        output = self.root / 'updated.gia'
        wrong_transform = copy.deepcopy(self.request)
        wrong_transform['entities'][0]['position']['x'] += 1
        wrong_environment = {**self.request, 'environments': [{'entity_id': 42}]}
        for original, edited, message in (
            (wrong_transform, self.request, 'Baseline request does not match'),
            (wrong_environment, wrong_environment, 'Baseline environment count'),
        ):
            with self.subTest(message=message):
                reference, report = self.write_preserving_reference(original, source, 'mismatch')
                with self.assertRaisesRegex(ValueError, message):
                    export_request_to_gia(edited, output, source_gia=source,
                                          env_reference=reference, baseline_report=report)
                self.assertFalse(output.exists())

    def test_preserving_applies_small_transform_edits_without_rewriting_untouched_fields(self):
        source = self.root / 'source.gia'
        export_request_to_gia(self.request, source)
        original = copy.deepcopy(self.request)
        original['entities'][0]['appearance']['opacity'] += 0.0002
        reference, report = self.write_preserving_reference(original, source, 'baseline')
        output = self.root / 'updated.gia'
        edited = copy.deepcopy(original)
        edited['entities'][0]['position']['x'] += 2 ** -22
        edited['entities'][0]['appearance']['color_rgb'] = 0x445566
        result = export_request_to_gia(edited, output, source_gia=source, env_reference=reference,
                                      baseline_report=report)
        self.assertEqual(result['preserving_summary']['changed_entities'], 1)
        actual = decode_gia_bytes(output.read_bytes())['entities'][0]
        self.assertEqual(actual['position'], edited['entities'][0]['position'])
        self.assertEqual(actual['appearance']['color_rgb'], 0x445566)
        self.assertEqual(actual['appearance']['opacity'], self.request['entities'][0]['appearance']['opacity'])

    def test_preserving_accepts_null_collision_defaults(self):
        self.request['entities'][0]['collision'] = None
        source = self.root / 'source.gia'
        output = self.root / 'copy.gia'
        export_request_to_gia(self.request, source)
        reference, report = self.write_preserving_reference(self.request, source, 'baseline')
        result = export_request_to_gia(self.request, output, source_gia=source,
                                      env_reference=reference, baseline_report=report)
        self.assertTrue(result['verification']['passed'])
        self.assertEqual(output.read_bytes(), source.read_bytes())

    def test_preserving_duplicate_names_follow_originals_when_positions_swap(self):
        original = self.request['entities'][0]
        duplicate = {**copy.deepcopy(original), 'entity_id': 124, 'position': {'x': -17.875, 'y': -4, 'z': 3}}
        entities, _ = normalize_input_document({'entities': [original, duplicate]})
        for backend in ('static', 'grouped'):
            with self.subTest(backend=backend):
                document = {'entities': pack_standalone_into_hosts(entities) if backend == 'grouped' else entities}
                source = self.root / f'{backend}-source.gia'
                export_request_to_gia(document, source, backend=backend)
                blob = source.read_bytes()
                unknown = _w_bytes(100, b'keep this unknown record')
                payload = blob[20:-4] + unknown
                source.write_bytes(struct.pack('>I', len(payload) + 20) + blob[4:16]
                                   + struct.pack('>I', len(payload)) + payload + blob[-4:])
                reference, report = self.write_preserving_reference(document, source, backend)
                output = self.root / f'{backend}-updated.gia'
                options = {'source_gia': source, 'env_reference': reference, 'baseline_report': report}
                export_request_to_gia(document, output, **options)
                self.assertEqual(output.read_bytes(), source.read_bytes())

                edited = copy.deepcopy(document)
                entities_to_swap = [e for e in edited['entities'] if e['name'] == original['name']]
                first, second = entities_to_swap
                first['position'], second['position'] = second['position'], first['position']
                edited['entities'].reverse()
                result = export_request_to_gia(edited, output, **options)
                self.assertTrue(result['verification']['passed'])
                self.assertEqual(result['preserving_summary']['changed_entities'], 2)

                by_id = {e['entity_id']: e for e in decode_gia_bytes(output.read_bytes())['entities']}
                for old in decode_gia_bytes(source.read_bytes())['entities']:
                    new = by_id[old['entity_id']]
                    self.assertEqual(new['gia_parent_id'], old['gia_parent_id'])
                    if old['name'] == original['name']:
                        paired = next(e for e in entities_to_swap if e['position'] != old['position'])
                        self.assertEqual(new['position'], paired['position'])
                self.assertTrue(output.read_bytes()[20:-4].endswith(unknown))
                self.req_path.write_text(json.dumps(edited), encoding='utf-8')
                compare_args = ('--source-gia', str(source), '--reference', str(reference),
                                '--baseline-report', str(report))
                comparison = self.compare_gia(output, *compare_args)
                self.assertEqual(comparison.returncode, 0, comparison.stdout + comparison.stderr)
                self.assertTrue(json.loads(comparison.stdout)['verification']['passed'])
                for swapped in entities_to_swap:
                    swapped['position']['x'] += 1
                self.req_path.write_text(json.dumps(edited), encoding='utf-8')
                self.assertEqual(self.compare_gia(output, *compare_args).returncode, 1)

    def test_preserving_independent_entities_compare_after_reordering(self):
        first = self.request['entities'][0]
        document = {'entities': [first, {**first, 'entity_id': 124, 'name': 'second part'}]}
        source = self.root / 'static.gia'
        export_request_to_gia(document, source)
        reference, report = self.write_preserving_reference(document, source, 'baseline')
        edited = copy.deepcopy(document)
        edited['entities'].reverse()
        edited['entities'][0]['position']['x'] += 2
        output = self.root / 'preserved.gia'
        export_request_to_gia(edited, output, source_gia=source, env_reference=reference, baseline_report=report)
        self.req_path.write_text(json.dumps(edited), encoding='utf-8')
        comparison = self.compare_gia(output)
        self.assertEqual(comparison.returncode, 0, comparison.stdout + comparison.stderr)

    def test_preserving_requires_unique_identity_within_wire_tolerance(self):
        first = self.request['entities'][0]
        for gap, ambiguous in ((2, False), (0.00009, True)):
            with self.subTest(gap=gap):
                second = copy.deepcopy(first)
                second['entity_id'] += 1
                second['position']['x'] += gap
                document = {'entities': [first, second]}
                source = self.root / f'static-{gap}.gia'
                export_request_to_gia(document, source)
                reference_doc = copy.deepcopy(document)
                for entity in reference_doc['entities']:
                    entity['position']['x'] += 0.00002
                    entity['position']['y'] += 0.00002
                reference, report = self.write_preserving_reference(reference_doc, source, f'baseline-{gap}')
                self.req_path.write_text(json.dumps(reference_doc), encoding='utf-8')
                self.assertEqual(self.compare_gia(source).returncode, 0)

                edited = copy.deepcopy(reference_doc)
                edited['entities'].reverse()
                edited['entities'][0]['position']['x'] += 1
                options = {'source_gia': source, 'env_reference': reference, 'baseline_report': report}
                output = self.root / f'preserved-{gap}.gia'
                if ambiguous:
                    with self.assertRaisesRegex(ValueError, 'Ambiguous baseline GIA identity'):
                        export_request_to_gia(edited, output, **options)
                    self.assertFalse(output.exists())
                    continue

                result = export_request_to_gia(edited, output, **options)
                self.assertTrue(result['verification']['passed'])
                original, updated = decode_gia_bytes(output.read_bytes())['entities']
                self.assertEqual(original['position'], first['position'])
                self.assertEqual(updated['position']['y'], second['position']['y'])
                self.assertAlmostEqual(updated['position']['x'], edited['entities'][0]['position']['x'], places=6)
                self.req_path.write_text(json.dumps(edited), encoding='utf-8')
                comparison = self.compare_gia(output, '--source-gia', str(source), '--reference', str(reference),
                                              '--baseline-report', str(report))
                self.assertEqual(comparison.returncode, 0, comparison.stdout + comparison.stderr)

    def test_preserving_rejects_invalid_scale_and_opacity_before_publishing(self):
        source = self.root / 'source.gia'
        export_request_to_gia(self.request, source)
        reference, report = self.write_preserving_reference(self.request, source, 'baseline')
        output = self.root / 'updated.gia'
        for group, field, value, message in (
            ('scale', 'x', 0, 'positive scale'),
            ('scale', 'x', -1, 'positive scale'),
            ('appearance', 'opacity', 110, 'Opacity'),
        ):
            with self.subTest(field=field, value=value):
                edited = copy.deepcopy(self.request)
                edited['entities'][0][group][field] = value
                with self.assertRaisesRegex(ValueError, message):
                    export_request_to_gia(edited, output, source_gia=source,
                                          env_reference=reference, baseline_report=report)
                self.assertFalse(output.exists())

    def test_preserving_ambiguous_duplicates_does_not_publish(self):
        original = self.request['entities'][0]
        document = {'entities': [original, {**copy.deepcopy(original), 'entity_id': 124}]}
        source = self.root / 'source.gia'
        export_request_to_gia(document, source)
        reference, report = self.write_preserving_reference(document, source, 'baseline')
        output = self.root / 'updated.gia'
        document['entities'][1]['position']['x'] = -9
        with self.assertRaisesRegex(ValueError, 'Ambiguous baseline GIA identity'):
            export_request_to_gia(document, output, source_gia=source, env_reference=reference, baseline_report=report)
        self.assertFalse(output.exists())

    def test_legacy_blend_wrapper_verifies_snapshot_and_refuses_overwrite(self):
        blender = find_blender()
        if not blender:
            self.skipTest('Requires Blender 4.x/5.x')
        source = self.root / 'source.gia'
        good = {'entities': normalize_input_document(self.request)[0]}
        export_request_to_gia(good, source)
        bad = copy.deepcopy(good)
        bad['entities'][0]['display']['display_type'] = 1
        cases = {
            'good': (good, None),
            'bad': (bad, 'Baseline request does not match'),
            'foreign': (good, 'Actual parent differs'),
            'orphan': (good, 'lack root role'),
        }
        script = self.root / 'write_blends.py'
        script.write_text(
            f"""import bpy, sys
sys.path.insert(0, {str(SCRIPTS / 'offline_gia')!r})
from offline_blend_extract import entity_local_matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
entity = {good['entities'][0]!r}
obj = bpy.data.objects.new(entity['name'], None)
scene.collection.objects.link(obj)
obj['gil_roundtrip_role'] = 'entity_root'
obj['gil_entity_id'] = str(entity['entity_id'])
obj['gil_prefab_id'] = entity['prefab_id']
obj['gil_entity_name'] = entity['name']
obj.matrix_local = entity_local_matrix(entity)
display = bpy.data.objects.new('Native display mesh', bpy.data.meshes.new('Native display mesh'))
scene.collection.objects.link(display)
display.parent = obj
display['gil_roundtrip_role'] = 'mesh_child'
display['gil_entity_id'] = entity['entity_id']
text = bpy.data.texts.new('Miliastra snapshot')
scene['miliastra_ugc_scene_text_name'] = text.name
for label, content in {[(label, json.dumps(doc)) for label, (doc, _) in cases.items()]!r}:
    if label == 'foreign':
        obj.parent = bpy.data.objects.new('Foreign parent', None)
        scene.collection.objects.link(obj.parent)
    if label == 'orphan':
        obj.parent = None
        display.parent = None
    text.clear()
    text.write(content)
    bpy.ops.wm.save_as_mainfile(filepath={str(self.root)!r} + '/' + label + '.blend')
""", encoding='utf-8')
        subprocess.run([blender, '--factory-startup', '--background', '--disable-autoexec', '--python-exit-code',
                        '1', '--python', str(script)], capture_output=True, check=True, timeout=60)

        for label, (document, expected_error) in cases.items():
            with self.subTest(label=label):
                reference, report = self.write_preserving_reference(document, source, label)
                output = self.root / f'{label}-result.gia'
                command = [sys.executable, '-B', '-X', 'utf8', str(SCRIPTS / 'offline_gia' / '离线导出.py'), '--blender', blender,
                           '--blend', str(self.root / f'{label}.blend'), '--source-gia', str(source),
                           '--reference', str(reference), '--baseline-report', str(report),
                           '--out', str(output), '--allow-unverified-appearance']
                if label == 'foreign':
                    command.extend(['--ignore-object', 'Foreign parent'])
                result = subprocess.run(command, capture_output=True, encoding='utf-8', timeout=120)
                if expected_error:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(expected_error, result.stderr)
                    self.assertFalse(output.exists())
                else:
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    payload = json.loads(result.stdout)
                    self.assertTrue(payload['verification']['passed'])
                    self.assertIn('Blender display-mesh edits', ' '.join(payload['warnings']))
                    self.assertEqual(output.read_bytes(), source.read_bytes())
                    refused = subprocess.run(command, capture_output=True, encoding='utf-8', timeout=120)
                    self.assertNotEqual(refused.returncode, 0)
                    self.assertIn('already exists', refused.stderr)
                    self.assertEqual(output.read_bytes(), source.read_bytes())


if __name__ == '__main__':
    unittest.main()
