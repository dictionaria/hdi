from collections import ChainMap
import copy
import pathlib
import mimetypes

from pydictionaria import sfm2cldf
from pydictionaria.sfm_lib import Database as SFM
from pydictionaria.dataset import Dataset as BaseDataset

MEDIA = '21625066'


def iter_media(media, catalog, checksums):
    checksums = {(r['objid'], r['fname']): r['md5'] for r in checksums}

    for m in media:
        m = dict(m)
        comps = m['Download_URL'].unsplit().split('/')
        objid, fname = comps[-2:]
        fname = pathlib.Path(fname)
        ext = mimetypes.guess_extension(m['Media_Type'])
        assert ext in {'.mp3', '.jpg', '.wav'}, ext
        m.update(
            ID=checksums[objid, fname.name],
            Name=f"{checksums[objid, fname.name]}{ext}",
            Download_URL=f'https://zenodo.org/records/{MEDIA}/files/media.zip',
            Path_In_Zip=f'media/{objid[:7]}/{objid}/{fname.name}',
        )
        yield m
        if fname.suffix.lower() == '.mp3':
            pass  # web.mp3 is the same file as the original mp3
        elif fname.suffix.lower() == '.wav':
            for derived in ['web.mp3']:
                d = copy.copy(m)
                d.update(
                    ID=checksums[objid, derived],
                    Name=f"{checksums[objid, derived]}.mp3",
                    Path_In_Zip=f'media/{objid[:7]}/{objid}/{derived}')
                yield d
        elif fname.suffix.lower() == '.jpg':
            for derived in ['web.jpg', 'thumbnail.jpg']:
                d = copy.copy(m)
                d.update(
                    ID=checksums[objid, derived],
                    Name=f"{checksums[objid, derived]}.jpg",
                    Path_In_Zip=f'media/{objid[:7]}/{objid}/{derived}')
                yield d
        else:
            raise ValueError(fname)


class Dataset(BaseDataset):
    dir = pathlib.Path(__file__).parent
    id = "hdi"

    def cmd_makecldf(self, args):
        with self.cldf_log() as cldf_log:
            tables = self.process_sfm(self.get_sfm(), cldf_log)
            tables.media = list(self.media_catalog.iter_media_rows(self.md.language.id))
            self.media_catalog.add_derived_media_references(tables.senses)
            self.media_catalog.add_derived_media_references(tables.entries)
            self.media_catalog.add_derived_media_references(tables.examples)

            self.make_schema(args.writer.cldf, tables)

            tables.ensure_required_columns(args.writer.cldf, cldf_log)
            tables.remove_senseless_entries(cldf_log)

        # output
        self.add_properties(args.writer.cldf)
        args.writer.objects['LanguageTable'] = [self.md.language_row()]
        tables.write(args.writer)
