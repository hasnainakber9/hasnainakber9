import pytest

import screen


def write(tmp_path, text, name="sites.csv"):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return str(p)


def test_good_file(tmp_path):
    sites, rejected = screen.read_sites(write(tmp_path, "name,latitude,longitude\nJacobabad,28.2813,68.4364\nSkardu,35.2871,75.6553\n"))
    assert [s["name"] for s in sites] == ["Jacobabad", "Skardu"] and not rejected
    assert sites[0]["id"] == "s01" and sites[0]["lat"] == 28.2813 and sites[0]["lon"] == 68.4364


def test_other_headers_semicolons_and_decimal_commas(tmp_path):
    sites, rejected = screen.read_sites(write(tmp_path, "\ufeffSite;Lat;Lon\nQuetta;30,1916;67,0008\n"))
    assert len(sites) == 1 and sites[0]["lat"] == 30.1916 and not rejected


def test_degree_signs_and_letters(tmp_path):
    sites, _ = screen.read_sites(write(tmp_path, "name,latitude,longitude\nGwadar,25.1086° N,62.3395 E\n"))
    assert sites[0]["lat"] == 25.1086 and sites[0]["lon"] == 62.3395


def test_bad_coordinates_are_rejected_with_a_reason(tmp_path):
    text = ("name,latitude,longitude\nA,abc,68.4\nB,,\nC,95,68\nD,28.3,190\nGood,28.2813,68.4364\n")
    sites, rejected = screen.read_sites(write(tmp_path, text))
    assert [s["name"] for s in sites] == ["Good"]
    assert [r["row"] for r in rejected] == [2, 3, 4, 5]
    assert "not a number" in rejected[0]["reason"] and "out of range" in rejected[2]["reason"]


def test_sites_outside_pakistan_are_rejected(tmp_path):
    text = "name,latitude,longitude\nDelhi,28.61,77.21\nKabul,34.53,69.17\nDubai,25.20,55.27\nLahore,31.55,74.34\n"
    sites, rejected = screen.read_sites(write(tmp_path, text))
    assert [s["name"] for s in sites] == ["Lahore"]
    assert len(rejected) == 3 and all("outside Pakistan" in r["reason"] for r in rejected)


def test_swapped_coordinates_get_a_hint(tmp_path):
    _, rejected = screen.read_sites(write(tmp_path, "name,latitude,longitude\nSwapped,68.4364,28.2813\n"))
    assert "swapped" in rejected[0]["reason"]


def test_border_and_coast_points_are_kept_with_a_note(tmp_path):
    sites, rejected = screen.read_sites(write(tmp_path, "name,latitude,longitude\nTorkham,34.12,71.09\nGwadar port,25.1086,62.3395\n"))
    assert len(sites) == 2 and not rejected
    assert "Check the coordinates" in sites[0]["note"]


def test_duplicate_names_and_missing_names(tmp_path):
    sites, _ = screen.read_sites(write(tmp_path, "name,latitude,longitude\nPlant,31.5,74.3\nPlant,30.2,71.4\n,25.4,68.4\n"))
    assert [s["name"] for s in sites] == ["Plant", "Plant (2)", "Site in row 4"]


def test_missing_columns_and_empty_files(tmp_path):
    with pytest.raises(screen.SiteError):
        screen.read_sites(write(tmp_path, "name,easting,northing\nA,1,2\n"))
    with pytest.raises(screen.SiteError):
        screen.read_sites(write(tmp_path, ""))
    with pytest.raises(screen.SiteError):
        screen.read_sites(write(tmp_path, "name,latitude,longitude\n"))
