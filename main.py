import os
from qanda import NepalPassportQA

def main():
    qa_system = NepalPassportQA()
    
    print("🇳🇵 Nepal Passport Q&A System 🇳🇵")
    print("=" * 50)
    
    # Always start fresh to ensure clean data
    if os.path.exists('embeddings'):
        import shutil
        shutil.rmtree('embeddings')
    if os.path.exists('nepal_passport_data.json'):
        os.remove('nepal_passport_data.json')
    
    print("Starting fresh scrape of key pages...")
    if not qa_system.setup_system():
        return
    
    print("\n🎯 Ask questions about Nepal passport!")
    print("Type 'quit' to exit.\n")
    
    while True:
        question = input("💬 Your question: ").strip()
        if question.lower() in ['quit', 'exit', 'q']:
            break
        if question:
            qa_system.ask_question(question)

if __name__ == "__main__":
    main()