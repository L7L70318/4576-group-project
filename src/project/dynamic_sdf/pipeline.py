from . import align_paper, align_extended, fit, bootstrap

def main():
    for alignment in (align_paper, align_extended):
        alignment.main()
        output = alignment.OUTPUT
        fit.main(output / "aligned_panel.csv", output)
        bootstrap.main(output / "aligned_panel.csv", output)

if __name__ == "__main__":
    main()
