import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("queued", type=int)
    args = parser.parse_args()
    print("status=ready" if args.queued >= 0 else "status=pending")


if __name__ == "__main__":
    main()
