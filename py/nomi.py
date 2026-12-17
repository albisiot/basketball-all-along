"""Nomi inventati ma verosimili, per nazionalità: lo staff dei club (medici, preparatori, osservatori,
analisti) e, nelle carriere con i giocatori inventati, giocatori e tecnici (LEG027, LEG035). Ripreso da nomi.py del
calcio; per il basket gli elenchi americani sono rifatti (con quelli afroamericani), quelli dei paesi del basket
allargati, e ci sono i paesi che il calcio non aveva (Lituania, Lettonia, Estonia, Sud Sudan…).

Ogni nazione ha una o più origini con il loro peso. Un'origine è una coppia di elenchi (nomi propri, cognomi) e uno
stile: nome e cognome; doppio cognome ispanico; soprannome brasiliano di una parola; cognome prima del nome per
la Corea e la Cina. Negli elenchi "_" sta per lo spazio e "nome:peso" dà un peso diverso da 1. I nomi dei
giocatori e dei tecnici veri si escludono passando `vietati` (forme normalizzate, vedi normalizza).
"""
import unicodedata


def _elenco(testo):
    voci, visti = [], set()
    for parola in testo.split():
        nome, _, peso = parola.partition(":")
        if nome not in visti:   # una voce ripetuta per sbaglio non pesa di più
            visti.add(nome)
            voci.append((nome.replace("_", " "), float(peso) if peso else 1.0))
    return voci


# ------------------------------------------------------------------ nomi propri
_NOMI_CALCIO = {k: _elenco(v) for k, v in {
    "italiani": """Alessandro Andrea Antonio Davide Daniele Federico Francesco Gabriele Giacomo Giorgio Giovanni
        Giuseppe Leonardo Lorenzo Luca Marco Matteo Mattia Michele Nicola Nicolò Paolo Pietro Riccardo Roberto Simone
        Stefano Tommaso Valerio Vincenzo Alberto Alessio Christian Claudio Cristian Diego Dario Domenico Edoardo
        Emanuele Enrico Fabio Fabrizio Filippo Gianluca Gianmarco Ivan Jacopo Manuel Massimo Mauro Maurizio Mirko
        Raffaele Salvatore Samuele Sergio Umberto Walter Angelo Carmine Ciro Cristiano Elia Ettore Gennaro Gioele
        Ludovico Mario Pasquale Pierluigi Rocco Saverio Tiziano Vittorio Achille Alfredo Arturo Bruno Carlo Cesare
        Corrado Dino Emilio Enzo Fausto Flavio Franco Gaetano Giulio Guido Luigi Marcello Ottavio Renato Rosario
        Sandro Silvio Ugo Vito Kevin Denis Giancarlo Gianfranco Pierpaolo Antonino Calogero Mariano Sebastiano
        Nazzareno Loris Nico Lapo Duccio Brando Tobia Iacopo""",
    "spagnoli": """Alejandro Álvaro Adrián Alberto Antonio Borja Carlos Daniel David Diego Eduardo Enrique Fernando
        Francisco Gonzalo Guillermo Héctor Hugo Ignacio Iker Iván Javier Jesús Jorge José Juan Julián Luis Manuel
        Marcos Mario Martín Miguel Nicolás Óscar Pablo Pedro Rafael Raúl Ricardo Roberto Rodrigo Rubén Samuel Sergio
        Tomás Unai Víctor Aitor Asier Ander Gorka Iñaki Mikel Jon Oier Xabier Jordi Marc Pau Oriol Gerard Albert
        Joan Àlex Arnau Eric Bruno Dani Fran Nacho Rafa Santi Toni Jaime Ángel Cristian Gabriel Joel Mateo Lucas
        Hugo Izan Andrés Emilio Esteban Felipe Ramón Ricard José_Luis Juan_Carlos Miguel_Ángel José_Manuel
        Juan_Antonio Francisco_Javier José_María Juan_Manuel""",
    "rioplatensi": """Agustín Alan Alejandro Alexis Bautista Braian Cristian Damián Darío Diego Emiliano Enzo Exequiel
        Ezequiel Facundo Federico Franco Gastón Germán Gerónimo Gonzalo Guillermo Gustavo Hernán Ignacio Joaquín
        Juan Julián Lautaro Leandro Leonel Lisandro Lucas Luciano Marcelo Mariano Martín Matías Mauro
        Maximiliano Nahuel Nehuén Nicolás Pablo Ramiro Rodrigo Santiago Sebastián Thiago Tomás Valentín Walter
        Gabriel Fernando Sergio Héctor Carlos Jorge José Luis Miguel Ángel Raúl Rubén Hugo Brian Kevin Jonathan
        Fabián Giuliano Bruno Mateo Benjamín Felipe Paulo Derlis Celso Óscar Richard Néstor Roque Blas Gerardo
        Mathías Brahian Juan_Pablo Juan_Manuel Juan_Ignacio Juan_Cruz Juan_Martín""",
    "andini": """Andrés Anderson Brayan Brian Camilo Carlos Cristian Daniel David Duván Edwin Eider Fredy Harold Jairo
        James Jhon Jhonatan Jefferson Jorge José Juan Kevin Luis Mateo Miguel Óscar Santiago Sebastián Wilmar
        Wilson Yeferson Yerson Yimmi Darwin Byron Ángel Piero Renato Paolo Christian Josef Junior Ronald Salomón
        Yangel Yordan Diego Alexander Freddy Johan Jeison Steven Andersson Deiver Dairon Frank Joao Romario
        Kendry Yaimar Jhonder Carlos_Andrés Juan_David Juan_Camilo Juan_Sebastián Luis_Fernando Jhon_Jairo""",
    "messicani": """Alan Alexis Andrés Ángel Brian Carlos César Diego Eduardo Edson Érick Fernando Francisco Gerardo
        Guillermo Héctor Hirving Hugo Israel Jaime Javier Jesús Jonathan Jorge José Juan Julián Luis Manuel
        Marco Mario Miguel Orbelín Óscar Rafael Raúl Ricardo Roberto Rodolfo Rogelio Santiago Sebastián Uriel
        Ulises Víctor Jair Efraín Alejandro Emilio Gilberto Ismael Omar Arturo Armando Benjamín Cristian Daniel
        Yeltsin Randall Kendall Johan Allan Bryan Joel Celso José_Juan Juan_Pablo Luis_Ángel""",
    "cileni": """Alexis Arturo Benjamín Bastián Carlos Claudio Cristóbal Diego Eduardo Esteban Felipe Francisco Gary
        Gonzalo Ignacio Jean Jorge José Juan Luciano Marcelo Matías Mauricio Nicolás Pablo Rodrigo Sebastián
        Vicente Charles Eugenio Erick Gabriel Iván Javier Joaquín Mark Paulo Rafael Tomás Víctor Darío Lucas
        Maximiliano Diego Damián""",
    "brasiliani": """Gabriel Lucas Matheus Pedro Guilherme Rafael Felipe Bruno Gustavo Thiago Vinícius Rodrigo
        Leonardo Eduardo Diego Fernando Marcelo Ricardo André Fábio Daniel Paulo Roberto Carlos Alexandre Luiz Luís
        João Victor Vitor Caio Igor Renan Renato Wellington Everton Éverton Cleiton Wesley Welington Jefferson
        Anderson Emerson Edson Gérson Ailton Adriano Alisson Arthur Artur Breno Bernardo Danilo Douglas Elias
        Fabrício Flávio Henrique Hugo Ítalo Jean Júlio Kaio Kauã Kléber Leandro Luan Marcos Maurício Murilo Natan
        Otávio Patrick Raphael Reinaldo Rogério Ronaldo Samuel Sandro Sérgio Tiago Tales Valdir Wagner Wanderson
        Willian Yago Yuri Zé Davi Enzo Heitor Nicolas Ruan Talles Wallace Cristiano Moisés Lázaro Gilberto Júnior
        Jorge Mateus Matheus Lucca Weverton Cássio Hélio Hernanes Jonathan Juan Kaique Ramon Rony Thalles
        Thiago Vágner Wendell Yan João_Pedro Pedro_Henrique Luiz_Felipe João_Victor Carlos_Eduardo Paulo_Henrique
        Luiz_Gustavo João_Paulo Marcos_Vinícius""",
    "portoghesi": """João José António Francisco Pedro Miguel Rui Nuno Tiago Diogo Gonçalo Rafael Ricardo Bruno
        André Hugo Luís Paulo Vítor Fábio Daniel Bernardo Rodrigo Tomás Duarte Martim Afonso Henrique Filipe Jorge
        Manuel Sérgio Carlos Hélder Nélson Renato Rúben Gil Joel Leandro Marco Mário Raúl Sandro Simão Vasco Xavier
        Fernando Eduardo Ivo Telmo Vitorino Domingos Alexandre Samuel Gustavo Lourenço Salvador Santiago David
        João_Pedro João_Mário João_Félix Pedro_Miguel Rui_Pedro""",
    "francesi": """Antoine Alexandre Adrien Baptiste Benjamin Bastien Clément Corentin Damien Dimitri Florian
        François Guillaume Hugo Jérémy Julien Kévin Léo Louis Lucas Mathieu Mathis Maxime Nicolas Olivier Pierre
        Quentin Raphaël Romain Sébastien Thomas Théo Valentin Vincent Yann Yohan Alexis Arnaud Aurélien Axel Bruno
        Cédric Christophe Cyril Dylan Enzo Étienne Fabien Franck Gaël Grégory Hervé Jordan Killian Laurent Loïc
        Ludovic Marc Marius Matthieu Mickaël Morgan Nathan Noah Paul Philippe Rémi Rémy Samuel Simon Steve Sylvain
        Thibault Thierry Timothée Tristan Victor William Yoann Jean Jules Gabin Lilian Anthony Benoît Didier
        Emmanuel Frédéric Gauthier Gilles Jérôme Lionel Mathéo Nolan Ryan Teddy Tanguy Erwan Gwénaël Maël Loris
        Jean-Philippe Jean-Baptiste Jean-Marc Pierre-Yves Jean-Christophe Jean-Charles Jean-Clair""",
    "magrebini": """Mohamed Mehdi Karim Yacine Youssef Sofiane Bilal Nabil Amine Hakim Samir Rachid Walid Adel Anis
        Ayoub Achraf Hamza Ilyes Ismaël Riyad Nassim Rayan Zakaria Abdelkader Abdellah Brahim Djamel Farid Hicham
        Ilias Imad Ismail Khalid Larbi Lyes Mounir Mourad Nadir Nordine Omar Othmane Redouane Saïd Salim Selim Sami
        Soufiane Tarik Yassine Yanis Younes Zinedine Aymen Haris Fayçal Hichem Houssem Malik Marouane Noussair
        Oussama Rafik Ryad Sabri Taha Wahbi Yahia Zakarya Abdelhak Anouar Badr Chadi Ilyas Mahmoud Mustapha""",
    "egiziani": """Mohamed Ahmed Mahmoud Mostafa Omar Amr Karim Hossam Tarek Ibrahim Ali Youssef Hassan Hussein
        Islam Sherif Walid Ramadan Saad Akram Ayman Emad Essam Hany Hazem Khaled Marwan Nabil Osama Sayed Tamer
        Yasser Ziad Abdallah Hamdi Magdy Mohsen Nasser Shady Taher Fathy Gamal""",
    "africani_ovest": """Moussa Ibrahima Mamadou Ousmane Cheikh Abdoulaye Aliou Lamine Pape Modou Sadio Idrissa Souleymane Seydou
        Boubacar Bakary Amadou Youssouf Mohamed Ismaïla Babacar Assane Alioune Djibril Malick Saliou Mbaye Habib
        Demba Samba Massamba Sékou Mamady Fodé Lassana Adama Salif Drissa Siaka Hamari Yacouba Ibrahim Issa
        Moctar Abdou Ablaye Bouna Cheikhou Dame Diafra El_Hadji Fallou Formose Iliman Khadim Mame Nampalys
        Ousseynou Racine Serigne Moustapha Aboubakar Kalifa Mahamadou Mohamadou Sidiki Tiémoué Yves Pierre Jean
        Christophe Joseph Louis Paul Michel""",
    "ivoriani": """Yves Serge Jean-Michel Didier Gervais Jean-Jacques Franck Wilfried Christian Junior Chris Arthur Jérémie
        Odilon Cyrille Ghislain Ange Hervé Jonathan Kouadio Koffi Kouamé Kouassi Yao Konan Brice Simon Aurélien
        Eric Max-Alain Fabrice Alain Thierry Landry Arnaud Willy Lassina Seydou Souleymane Bakary Abdoul Ibrahim
        Sékou Mamadou Siaka Karim Hamed Jean-Philippe Romaric Emmanuel Evrard Guy-Roland Maxime Nicolas Oumar
        Wilfried_Stephane""",
    "africani_centro": """Jean Pierre Joseph Paul Patrick Christian Cédric Fabrice Gaël Hervé Landry Olivier Pacôme
        Samuel Stéphane Vincent Yannick André Benjamin Bertrand Brice Charles Clinton Collins Désiré Didier Dieudonné
        Emmanuel Eric Franck Georges Guy Jacques Jérôme Junior Léandre Marc Martin Nicolas Rigobert Roger Salomon
        Serge Stève Thomas Arnaud Aurélien Chancel Cédrick Dylan Elie Fiston Glody Grâce Héritier Jonathan Joël
        Merveille Prince Trésor Tshibola Yannis Christopher Kévin Moïse Nathan Rodrigue Silas""",
    "nigeriani": """Chinedu Emeka Obinna Chidi Ikechukwu Nnamdi Uche Chukwuemeka Kelechi Ifeanyi Chibuzor Onyekachi
        Tochukwu Ebuka Somto Oluwaseun Olamide Tunde Ayodele Babatunde Femi Kayode Segun Gbenga Dapo Tobi Tolu
        Ademola Adebayo Olumide Bolaji Kunle Sunday Samuel Emmanuel Daniel David Joseph John Peter Paul Michael
        Victor Moses Gabriel Henry Kingsley Godwin Friday Monday Godfrey Ahmed Ibrahim Musa Abubakar Aliyu Umar
        Usman Bashir Yusuf Sani Shehu Taiwo Kehinde Wilfred Christian Stephen Promise Precious Success Chisom
        Ebere Ikenna Uzoma Ekene Junior Alex Calvin""",
    "ghanesi": """Kwame Kofi Kwabena Kwaku Kwadwo Yaw Kojo Kwesi Kobina Ekow Fiifi Nana Emmanuel Samuel Daniel
        Michael Joseph Isaac Ebenezer Richmond Derrick Prince Jordan Gideon Felix Bernard Patrick Mohammed Abdul
        Ibrahim Majeed Rashid Iddrisu Mubarak Solomon Godfred Benjamin Joshua Mark Thomas Elvis Kelvin Eric Ernest
        Frank Jerry Seth Anthony Augustine""",
    "inglesi": """James Jack Harry Thomas George Oliver William Joshua Daniel Samuel Joseph Charlie Matthew Ryan
        Luke Benjamin Jake Callum Lewis Kieran Connor Jordan Nathan Liam Adam Alex Ben Danny Tom Josh Sam Joe Will
        Max Owen Mason Tyler Reece Jamie Aaron Ashley Bradley Craig Dean Gary Jason Kyle Lee Mark Paul Steven Stuart
        Wayne Chris Michael Robert Richard Andrew John David Peter Anthony Kevin Neil Simon Ian Martin Phil Rob Rhys
        Ethan Dominic Freddie Archie Alfie Toby Elliot Jacob Morgan Curtis Darren Darnell Jermaine Tyrone Marcus
        Leon Nathaniel Theo Kai Ollie Joel Noah Louis Jayden Kane Jordan Lloyd Harvey Brandon Kelvin Dwight Trevor
        Ross Grant Scott Dale Tony""",
    "caraibici": """Marcus Jermaine Tyrone Darnell Leon Kemar Andre Ricardo Damion Rohan Kevaughn Shamar Kadeem
        Romario Theo Isaac Reiss Ethan Kyle Malik Jamal Nathaniel Raheem Devon Dwayne Clinton Wes Junior Trey
        Kemoy Daniel Joel""",
    "scozzesi": """Callum Ross Craig Ewan Fraser Euan Lewis Kyle Jamie Scott Calum Murray Angus Hamish Gregor
        Alasdair Duncan Iain Kenny Stuart Andy Darren Gary Grant Ryan Liam Connor Lennon Blair Barry Kieran Declan
        Robbie Steven Neil Graeme Gordon Lachlan Finlay Brodie""",
    "irlandesi": """Seán Seamus Conor Cian Darragh Eoin Ciarán Niall Oisín Rory Shane Aidan Dara Fionn Cillian
        Ronan Kevin Patrick Declan Dermot Colm Brendan Liam Padraig Tadhg Killian Eoghan Barry Gavin Stephen Jason
        Kieran Robbie Jamie Evan Adam Callum""",
    "gallesi": """Rhys Dafydd Gareth Owain Iwan Gethin Aled Huw Ieuan Rhodri Emyr Llŷr Tomos Osian Gwion Cai Elis
        Ioan Dylan Jac Morgan Evan Lloyd Wyn Rhydian Ethan Ben Jake Joe Tom Harry Matthew Daniel Ryan""",
    "americani": """Michael Christopher Matthew Joshua Andrew Daniel Tyler Brandon Ryan Justin Kyle Jacob Zachary
        Austin Cody Dylan Logan Hunter Cole Chase Tanner Brady Mason Carter Jackson Aidan Caleb Gavin Wyatt Evan
        Jordan DeAndre Darius Malik Jalen Trey Brenden Weston Gianluca Christian Paxton Haji Jozy Timothy Sebastian
        Mark Paul Kellyn Reggie Miles Jesse Jeremy Clint Landon Bobby Tim Eric DaMarcus Brian Nick Alex""",
    "tedeschi": """Lukas Leon Jonas Felix Maximilian Paul Luca Niklas Tim Jan Julian David Florian Tobias Philipp
        Kevin Marco Dennis Sebastian Christian Daniel Michael Thomas Stefan Andreas Markus Matthias Patrick Benedikt
        Moritz Johannes Simon Fabian Dominik Marcel Sven Timo Robin Pascal Nico Kai Lars Jannik Jonathan Lennart
        Malte Hendrik Henrik Konstantin Ben Finn Noah Elias Tom Erik Mats Ole Torben Bastian Dirk Uwe Jürgen Klaus
        Ralf Holger Jens Frank Thorsten Carsten Mario Marvin Kerem Can Serdar Leroy Jamal Karim Emre Armin Alexander
        Oliver Manuel Joshua Leonardo Benjamin Valentin Vincent Jakob Lorenz Ludwig""",
    "olandesi": """Daan Bram Sem Lars Thijs Jesse Luuk Milan Stijn Ruben Tim Kevin Jeroen Bas Joost Sander Wouter
        Niels Rick Koen Mark Dennis Jasper Robin Gijs Teun Sven Stefan Jordy Davy Jordi Ricardo Erik Frank Arjen
        Dirk Pieter Jan Wesley Rutger Floris Joep Mees Siem Thom Bart Jurriën Quinten Ryan Steven Brian Jeffrey
        Glenn Sebastiaan Jens Maarten Michiel Frenkie Matthijs Tijjani Xavi Jerdy Calvin Denzel Jairo Quincy
        Mitchell Kenneth Edgar Clarence Patrick Danny Jurgen Romano""",
    "fiamminghi": """Thomas Wout Jelle Arne Jens Pieter Lander Siebe Senne Brecht Bram Jonas Simon Kobe Maarten
        Stijn Wannes Dries Toon Jeroen Kevin Yannick Hans Tim Glenn Sander Michiel Joris Bert Koen Thibaut Dieter
        Laurens Ruben Mats Jarne Robbe Kenneth Steven Dennis""",
    "svedesi": """Erik Lars Anders Johan Karl Nils Oscar Gustav Axel Viktor Emil Filip Hugo Isak Jonathan Linus
        Ludvig Marcus Mattias Pontus Rasmus Robin Sebastian Simon Albin Alexander Anton Dejan Gabriel Jesper Joakim
        Kristoffer Mikael Niklas Oskar Patrik Per Samuel Sven Tobias Henrik Andreas Daniel Fredrik Magnus Martin
        Olof Pär Tomas Ulf Björn Elias Jacob Melker Hampus Viggo Love""",
    "danesi_norvegesi": """Mads Rasmus Kasper Mikkel Jonas Frederik Christian Andreas Simon Emil Mathias Oliver
        Magnus Lucas Victor Nikolaj Anders Jesper Thomas Martin Morten Søren Niels Jens Lars Henrik Kristian Jakob
        Daniel Peter Mathias Tobias Sebastian Jonas Ole Erling Kristoffer Fredrik Håkon Sander Eirik Even Sindre
        Vegard Stian Tore Ståle Øyvind Jørgen Bjørn Halvor Martin Aksel Marius Mohamed Patrick Joachim Ruben
        Alexander Sondre Markus Torgeir Morten Kjetil Espen""",
    "finlandesi": """Mikko Jukka Teemu Janne Antti Juha Ville Tuomas Joni Jani Lauri Eero Joel Aleksi Niko Riku
        Sami Jussi Kari Petri Pyry Onni Leo Eetu Robin Oliver Daniel Glen Rasmus Tim Fredrik""",
    "islandesi": """Gunnar Jón Sigurður Guðmundur Einar Kristján Ólafur Magnús Stefán Björn Helgi Arnar Hannes
        Birkir Aron Rúnar Kári Ragnar Hörður Jóhann Alfreð Viðar Ari Hólmar Sverrir Arnór Ísak Andri Jökull Hákon
        Mikael Willum Elías Davíð Þórir Atli Egill Logi Hlynur Daníel Brynjar Óskar Valur Teitur""",
    "croati": """Ivan Luka Marko Ante Josip Mario Tomislav Domagoj Dario Mateo Matej Filip Petar Nikola Duje Bruno
        Andrej Kristijan Lovro Toni Hrvoje Dejan Milan Zvonimir Krešimir Igor Stjepan Damir Davor Goran Robert
        Mislav Šime Borna Josko Dominik Karlo Fran Jakov Martin Marin Tin Vedran""",
    "serbi": """Nikola Aleksandar Dušan Nemanja Stefan Marko Miloš Lazar Luka Uroš Filip Vladimir Strahinja Andrija
        Đorđe Mihajlo Ognjen Petar Srđan Zoran Dragan Milan Goran Branislav Darko Dejan Ivan Mladen Nenad Predrag
        Saša Slobodan Veljko Vukašin Bogdan Dimitrije Ljubomir Radoslav Sergej Danilo Matija Vanja""",
    "bosniaci": """Edin Haris Amer Emir Elvir Kenan Armin Adnan Asmir Ermin Senad Sead Mirza Sanjin Muhamed Eldin
        Samir Dženan Ermedin Benjamin Anel Amar Tarik Dino Ibrahim Jasmin Almir Hasan Izet Zlatan Vedad Ermin""",
    "sloveni": """Jan Luka Žiga Matej Nejc Rok Tilen Jaka Jure Blaž Domen Jošt Andraž Gregor Miha Jasmin Aljaž
        Benjamin Petar Timi Adam Josip Martin Sandi Valter""",
    "polacchi": """Jakub Kacper Mateusz Szymon Bartosz Michał Piotr Paweł Krzysztof Tomasz Łukasz Kamil Marcin
        Wojciech Damian Dawid Adrian Arkadiusz Grzegorz Przemysław Sebastian Rafał Maciej Patryk Artur Jan Karol
        Filip Adam Igor Oskar Kryspin Bartłomiej Jarosław Dariusz Mariusz Andrzej Jacek Robert Marek Zbigniew""",
    "cechi": """Jakub Jan Tomáš Lukáš Martin Ondřej Petr Pavel Jiří Michal David Vojtěch Matěj Adam Filip Daniel
        Patrik Václav Radek Roman Marek Josef Ladislav Vladimír Milan Dominik Štěpán Antonín Libor Aleš Zdeněk Jaroslav
        Marián Peter Juraj Ľubomír Miroslav Róbert Stanislav Šimon""",
    "ungheresi": """Bence Ádám Dániel Dávid Máté Balázs Gergő Krisztián Zoltán Attila Péter Tamás László Gábor
        Norbert Roland Ákos Barnabás Dominik Levente Márton Milán Bálint Kristóf Szabolcs Csaba Zsolt Tibor Ferenc
        István Endre Loránd""",
    "rumeni": """Andrei Alexandru Ionuț Mihai Florin Cristian Răzvan Bogdan Gabriel Adrian Ciprian Claudiu Cosmin
        Dan Denis Dorin Dragoș Eduard Florinel Gheorghe Ianis Lucian Marius Nicolae Ovidiu Paul Radu Sorin Ștefan
        Tudor Valentin Vlad Constantin Darius Octavian""",
    "bulgari": """Georgi Ivan Dimitar Nikolay Petar Stoyan Hristo Todor Kiril Martin Valentin Svetoslav Atanas
        Kristiyan Borislav Bozhidar Radoslav Veselin Zhivko Plamen Stanislav Iliya Yordan Andrey Preslav""",
    "greci": """Giorgos Dimitris Kostas Nikos Giannis Panagiotis Christos Vasilis Thanasis Michalis Stelios Sotiris
        Lazaros Manolis Kyriakos Anastasios Fotis Petros Andreas Alexandros Pantelis Spyros Charalampos Theodoros
        Evangelos Ioannis Konstantinos Savvas Tasos Vangelis Pavlos Lefteris Antonis Marios Dimos""",
    "turchi": """Emre Burak Mehmet Mustafa Ahmet Ali Hakan Arda Kerem Cengiz Oğuz Ozan Okay Ömer Berkay Cenk Deniz
        Doğukan Efe Enes Ferdi Furkan Halil İrfan İsmail Kaan Kenan Mert Muhammed Onur Orkun Salih Semih Serdar
        Sinan Tolga Tuncay Uğur Umut Volkan Yusuf Zeki Barış Batuhan Berk Can Çağlar Egemen Eren Gökhan Hasan Kubilay
        Merih Necati Selçuk Taylan""",
    "russi": """Aleksandr Aleksey Andrey Anton Artyom Daniil Denis Dmitri Egor Fyodor Georgi Igor Ilya Ivan Kirill
        Konstantin Maksim Matvey Mikhail Nikita Nikolay Oleg Pavel Roman Ruslan Sergey Stanislav Timur Vadim
        Valeri Viktor Vladimir Vladislav Vyacheslav Yuri Arseni Zakhar Rifat Marat Rinat Alan Soslan""",
    "ucraini": """Oleksandr Andriy Mykola Serhiy Volodymyr Dmytro Yevhen Taras Ruslan Vitaliy Bohdan Artem Mykhailo
        Ihor Oleh Yaroslav Maksym Vladyslav Roman Viktor Yuriy Denys Ivan Anatoliy Vasyl Illia Heorhiy Danylo
        Valeriy Petro Stepan Nazar""",
    "giapponesi": """Takumi Daichi Kaito Ren Haruto Sota Yuto Riku Kenta Shota Ryota Yuki Kazuki Daiki Takuya Kenji
        Hiroshi Takeshi Naoki Yusuke Kohei Shun Tsubasa Hayato Ryo Sho Kei Taiga Kota Yuma Itsuki Hiroki Masato
        Tomoya Kazuya Shinji Atsushi Makoto Satoshi Yoshiki Koki Junya Kyosuke Ryosuke Keisuke Shuto Gaku Akira
        Genki Hikaru Wataru Yosuke Takahiro Masaya Kosuke Yuya Shogo Tatsuya Naoya Kengo Yuichi Akihiro Takayuki
        Reo Ayumu Hiroto Kaoru Mizuki Seiya Shoma Yuta Joel Leo""",
    "turchi_germania": "Kerem Emre Mesut İlkay Kaan Deniz Can Mert Serdar Hakan Tolga Yunus Enes Ömer Kenan Arda",
    "australiani": """Jack Josh Mitchell Jackson Riley Lachlan Harrison Cooper Bailey Brandon Connor Jordan Kye
        Nathan Tom Trent Wade Aiden Craig Harry Mathew Aziz Mark Tim Luke Jamie Jason Ryan Daniel Sam Max Ajdin
        Milos Awer Garang Thomas Kusini Nestory Alessandro""",
    "persiani": """Ali Mehdi Reza Mohammad Hossein Amir Saeed Masoud Karim Javad Ehsan Alireza Ramin Morteza Milad Majid
        Omid Payam Vahid Ashkan Saman Arash Farhad Kaveh Behnam Hamed Navid Pejman Sina Siavash Babak Mehrdad
        Rouzbeh Saber Aria Shahab Hadi Hamid Abbas Mohsen Hassan Akbar Jalal Kamran Kourosh Mazyar Nima Pouya
        Shahin Soroush Yousef""",
    "arabi": """Mohammed Abdullah Abdulrahman Fahad Salem Saud Nawaf Sultan Khalid Faisal Turki Yasser Hassan Ali Omar
        Saleh Majed Nasser Abdulaziz Hamad Mansour Waleed Ahmed Bandar Hattan Firas Hussein Mustafa Ayman Akram
        Amjad Bassam Karrar Mohanad Alaa Humam Rayan Abdulelah Muteb Ziyad Nayef Yousef Ibrahim Tariq Marwan
        Saad Jaber Rashid Hamdan Meshal Osama""",
    "sudafricani": """Thabo Sipho Themba Bongani Lebo Teboho Siyabonga Lyle Percy Keagan Thulani Mandla Sibusiso Kamohelo
        Bradley Dean Grant Jayden Lerato Mothobi Ntsako Oupa Siphesihle Tshepo Vincent Zakhele Gift Teko Aubrey
        Luther Katlego Andile Lwazi Sifiso Mpho Kagiso Ruan Brandon Kyle Ethan Jody Reeve Tumelo Neo""",
    "ebrei": """Eran Yossi Tal Omer Dor Eli Itay Shon Liel Manor Dan Ofir Gil Nir Ronen Yonatan Idan Amit Moshe Avi
        Tomer Lior Shay Neta Ido Guy Roy Yarden Raz Ilay Matan Ariel Daniel Yoav Itamar Alon Erez Hen Oren""",
    "albanesi": """Arbër Armando Berat Elseid Ermir Endrit Etrit Fatos Ilir Kristjan Klaus Lorik Marash Mërgim Milot Nedim
        Qazim Rey Sokol Taulant Valon Ylber Agon Arlind Besart Driton Edon Fisnik Gentian Jasir Leart Medon Rron
        Vedat Arijan Altin Andi Blerim Dritan Ervin Florian Genc Kledi Lindon Redon Elton Erjon Amir""",
    "georgiani": """Giorgi Levan Davit Nika Luka Otar Zurab Irakli Lasha Saba Guram Shota Vakhtang Gocha Kakha Mamuka Revaz
        Temur Tornike Beka Giga Budu Jaba Anzor Archil Valeri Sandro Gela Badri Nodar Vladimer Lado Merab Ucha
        Gaga""",
    "macedoni": """Aleksandar Goran Darko Stefan Enis Boban Bojan Nikola Vlatko Kire Tihomir Milan Dimitar Filip Visar Jani
        Agim Arijan Daniel Marjan Ilija Velijan Bobi Mario Mirko Zoran Andrej Todor David Hristijan""",
    "cinesi": """Wei Lei Jun Hao Peng Tao Yang Bin Chen Xin Jie Long Kai Bo Fei Hui Yi Zhe Yu Ming Qiang Gang Feng Rui
        Jian Haoran Zhiyuan Junjie Jiahao Yuxuan Zihao Tianyi Bowen Chenxi Hanbo Zhenyu Xiaodong Shuai Wenjun
        Yuning Jinxian Shihao Zhengyu Weijie Yiming Haodong Pengfei Junwei Liangming Xuepeng""",
    "haitiani": """Jean Pierre Duckens Derrick Mechack Carlens Ricardo Bryan Kevin Steeven Danley Jems Wilde Johnny
        Woodensky Frantz Leverton Kervens Ronaldo Steven Fafa Herve Alex Garven Josué Wilner Mikaël""",
    "togolesi": """Kodjo Kossi Komlan Yao Koffi Kokou Kwami Kafui Emmanuel Serge Moustapha Abdoul Ismaïla Gilles Peniel
        Floyd Josué Yendoutié Elom""",
}.items()}

# ------------------------------------------------------------------ cognomi
_COGNOMI_CALCIO = {k: _elenco(v) for k, v in {
    "italiani": """Rossi Russo Ferrari Esposito Bianchi Romano Colombo Ricci Marino Greco Bruno Gallo Conti De_Luca
        Mancini Costa Giordano Rizzo Lombardi Moretti Barbieri Fontana Santoro Mariani Rinaldi Caruso Ferrara Galli
        Martini Leone Longo Gentile Martinelli Vitale Lombardo Serra Coppola De_Santis D'Angelo Marchetti Parisi
        Villa Conte Ferraro Ferri Fabbri Bianco Marini Grasso Valentini Messina Sala De_Angelis Gatti Pellegrini
        Palumbo Sanna Farina Rizzi Monti Cattaneo Morelli Amato Silvestri Mazza Testa Grassi Pellegrino Carbone
        Giuliani Benedetti Barone Rossetti Caputo Montanari Guerra Palmieri Bernardi Martino Fiore De_Rosa Ferretti
        Bellini Basile Riva Donati Piras Vitali Battaglia Sartori Neri Costantini Milani Pagano Ruggiero Sorrentino
        D'Amico Orlando Negri Mele Bassi Pace Ruggeri Carta Bellucci Morandi Ceccarelli Tedesco Cirillo Bertolini
        Cocco Bonetti Fumagalli Brambilla Galbiati Zanella Bortolotti Pavan Zanon Furlan Visentin Boscolo Zago
        Dal_Santo Dalla_Valle Bortolin Cecchini Pieri Baldini Lazzari Guidi Bonini Magnani Bertoni Ferrini Corsi
        Paoli Nardi Cappelli Righi Bartoli Lolli Cavalli Spinelli Lucchesi Mazzoni Tosi Benassi Melis Murgia Pinna
        Porcu Deiana Loi Usai Mura Fadda Cossu Lai Atzeni Spanu Puddu Siciliano Lo_Presti La_Rosa Licata Scuderi
        Barbagallo Pappalardo Musumeci Lo_Bianco Calabrese Napolitano Iovine Capasso Cozzolino Improta Sannino
        Vastola De_Simone Falco Gargiulo Iorio Scognamiglio Ambrosio Abate Pugliese Lorusso Losito Di_Bari Colella
        Mastrangelo Di_Marco Di_Lorenzo Di_Gregorio Del_Prete Del_Vecchio Della_Rocca Fiorentino Toscano Ferrante
        Ferraioli Granata Maiorano Raimondi Santangelo Sciarra Tagliaferri Terranova Valente Zito Zappalà Zampieri
        Zanin Agostini Angelini Antonelli Baroni Bellotti Benvenuti Bianchini Biagi Boni Brunetti Buzzi Campana
        Canepa Carli Casali Castelli Cavallo Cesari Colonna Corradi Cortese Crespi Dini Fabbrini Fantini Fedeli
        Fiorini Fortunato Franchi Gallina Garofalo Gasparini Ghezzi Giannini Gori Grandi Ianni Landi Leoni Lupi
        Magri Manzi Marras Marzano Masi Medici Merlo Montagna Morini Nocera Olivieri Orsini Pagani Pastore Perrone
        Petrucci Piccolo Pini Poli Porta Puglisi Quaranta Ravasi Rocchi Rota Rubino Salvi Santini Sarti Scotti
        Sereni Spada Stella Tarantino Tassi Valli Venturi Vinci Zanoni Zucchi Cappello D'Alessandro Di_Matteo
        Falcone Ferrigno Iannone Lanzafame Mancuso Marotta Micheli Novelli Parodi Pesce Piccinini Rinaudo Scaglia
        Tamburini Tortora Vanni Zaccaria Cipriani Coletta Di_Pietro Mercuri Paolucci Ranieri Sabatini Tucci""",
    "ispanici": """García Rodríguez González Fernández López Martínez Sánchez Pérez Gómez Martín Jiménez Ruiz Hernández
        Díaz Moreno Muñoz Álvarez Romero Alonso Gutiérrez Navarro Torres Domínguez Vázquez Ramos Gil Ramírez
        Serrano Blanco Molina Morales Suárez Ortega Delgado Castro Ortiz Rubio Marín Sanz Núñez Iglesias Medina
        Garrido Cortés Castillo Santos Lozano Guerrero Cano Prieto Méndez Cruz Calvo Gallego Vidal León Márquez
        Herrera Peña Flores Cabrera Campos Vega Fuentes Carrasco Diez Caballero Reyes Nieto Aguilar Pascual
        Santana Herrero Lorenzo Montero Hidalgo Giménez Ibáñez Ferrer Durán Santiago Benítez Mora Vicente Vargas
        Arias Carmona Crespo Román Pastor Soto Sáez Velasco Moya Soler Parra Esteban Bravo Gallardo Rojas Pardo
        Merino Franco Espinosa Izquierdo Lara Rivas Silva Rivera Casado Arroyo Redondo Camacho Rey Vera Otero
        Luque Galán Montes Ríos Sierra Segura Carrillo Marcos Marti Soriano Mendoza Robles Bernal Vila Quintana
        Valero Benito Acosta Toledo Salazar Escobar Villalba Ponce Cuesta Aguirre""",
    "baschi_catalani": """Echeverría Etxeberria Goikoetxea Aranburu Olabarria Uribe Aguirrezabala Larrañaga Iturralde Mendieta
        Zabaleta Garmendia Agirre Elizondo Ugarte Bengoetxea Gorriti Lasa Martiarena Urrutia Zubeldia Arregi
        Elustondo Iriarte Puig Vilanova Roca Casals Bosch Pujol Sala Mas Font Riera Serra Codina Vidal Ferrer
        Soler Pons Roig Sabater Batlle Colomer Duran Grau Mir Oliver Planas Rius Sunyer Torrent Vives Masip
        Busquets Comas Gil Prats Rovira""",
    "rioplatensi": """Almada Barrios Coronel Ferreyra Godoy Ledesma Leguizamón Lucero Luna Monzón Ojeda Quiroga Sosa
        Villarreal Zárate Abreu Amaral Gularte Olivera Pereyra Rodales Sequeira Techera Viera Acuña Cufré
        Paredes Galarza Insaurralde Maidana Medina Mansilla Palacios Peralta Saravia Báez Aquino Arias Bustos
        Cardozo Correa Escudero Funes Gaitán Iturbe Lescano Mendoza Nieva Ocampo Pizarro Rojas Rivero Silva
        Toledo Vázquez Zapata Bentos Curbelo Da_Rosa De_León Fagúndez Lemos Nández Pintos Píriz Ramírez Suárez""",
    "paraguaiani": """Benegas Cabañas Cardozo Duarte Ayala Florentín Insfrán Lezcano Ortigoza Riveros Sanabria Villalba
        Alderete Arzamendia Bareiro Cáceres Enciso Fretes Galeano Gamarra Giménez Haedo Irala Larrea Morínigo
        Ojeda Paniagua Recalde Romero Samudio Santacruz Talavera Valdez Verón Zaracho Acosta Báez Benítez
        Espínola Garay Ortiz Rojas""",
    "cileni": """Fuenzalida Henríquez Jara Lagos Maldonado Medel Orellana Pizarro Poblete Riquelme Sepúlveda Tapia Valdés
        Vergara Villagra Zamora Bustos Cáceres Figueroa Godoy Alarcón Araya Carrasco Contreras Espinoza Fuentes
        Garrido Guzmán Hormazábal Leiva Meneses Navarrete Olivares Opazo Parra Quiroz Saavedra Salas Soto Toro
        Ulloa Valenzuela Yáñez Bravo Cortés Díaz Fernández González Muñoz Rojas Silva Vidal""",
    "andini": """Mejía Zapata Cárdenas Ospina Quintero Valencia Arango Montoya Restrepo Londoño Cardona Gaviria Osorio
        Pineda Rendón Salcedo Villa Mosquera Valoyes Murillo Rengifo Caicedo Angulo Arboleda Mina Hurtado
        Estupiñán Preciado Quiñónez Castillo Plata Ibarra Rondón Seijas Rincón Lucena Palacios Cuéllar Ordóñez
        Bonilla Rosales Bermúdez Benavides Paredes Huamán Quispe Zambrano Arroyo Ayoví Mena Cortez Bolaños Chará
        Moreno Rodríguez González Martínez Hernández Gómez Díaz Torres Vargas Ramírez Rojas""",
    "messicani": """Arellano Ávila Corona Chávez Estrada Gallegos Guzmán Ibarra Lira Macías Montiel Navarrete Ochoa Orozco
        Pacheco Rentería Salcido Tovar Trejo Valdez Velázquez Zavala Alvarado Cervantes Herrera Juárez Lozano
        Magallón Mendoza Sandoval Tapia Villalobos Zamudio Arrieta Bermúdez Bolaños Calderón Cordero Chacón
        Esquivel Fallas Granados Madrigal Mora Quesada Solís Ugalde Vargas Hernández García Martínez López
        González Pérez Sánchez Ramírez Flores Gómez Reyes Cruz Morales Jiménez Rodríguez Gutiérrez Rojas""",
    "brasiliani": """Silva Santos Oliveira Souza Sousa Rodrigues Ferreira Alves Pereira Lima Gomes Costa Ribeiro
        Martins Carvalho Almeida Lopes Soares Fernandes Vieira Barbosa Rocha Dias Nascimento Andrade Moreira Nunes
        Marques Machado Mendes Freitas Cardoso Ramos Gonçalves Santana Teixeira Araújo Cavalcanti Pinto Correia
        Batista Moraes Campos Monteiro Reis Castro Coelho Miranda Brito Farias Pires Bezerra Cunha Medeiros Barros
        Fonseca Leite Rezende Siqueira Sampaio Peixoto Matos Tavares Xavier Guimarães Bastos Queiroz Moura Pacheco
        Aguiar Viana Rangel Salles Lacerda Paiva Dantas Damasceno Assunção Bittencourt Brandão Camargo Caldeira
        Esteves Fagundes Figueiredo Guedes Jardim Lins Macedo Magalhães Meireles Morais Nogueira Prado Quintana Sá
        Toledo Valente Vasconcelos Albuquerque Amorim Azevedo Bento Borges Carneiro Conceição Cordeiro Duarte
        Falcão Franco Galvão Henriques Leal Luz Maia Malta Mesquita Muniz Neves Novaes Paixão Portela Prates
        Resende Ribas Sales Seixas Serra Simões Tenório Torres Vidal Zanetti Bertoldi Schmidt Kunz Vogel Hoffmann
        Rossato Dal_Pozzo Basso Menezes Arruda Bueno Chagas Delgado Eller Fortes Goulart Honório Jesus Lemos""",
    "soprannomi_br": """Dudu Biro Tinga Zezinho Dedé Nenê Pepê Tetê Fábinho Guga Lelê Juca Tuta Zinho
        Toninho Marquinho Paulinho Pedrinho Luizinho Joãozinho Serginho Juninho Carlinhos Chiquinho
        Celsinho Andrezinho Edinho Leandrinho Tiaguinho Rafinha Felipinho
        Gegê Baiano Paraíba Pará Maranhão Goiano Mineiro Alemão Índio Cacau Caju Canário Gaúcho Galo""",
    "portoghesi": """Silva Santos Ferreira Pereira Oliveira Costa Rodrigues Martins Jesus Sousa Fernandes Gonçalves
        Gomes Lopes Marques Alves Almeida Ribeiro Pinto Carvalho Teixeira Moreira Correia Mendes Nunes Soares Vieira
        Monteiro Cardoso Rocha Raposo Neves Coelho Cruz Cunha Pires Ramos Reis Simões Antunes Matos Fonseca Machado
        Araújo Barbosa Tavares Lourenço Castro Figueiredo Azevedo Freitas Silvestre Medeiros Magalhães Mota Amaral
        Baptista Barros Bastos Brandão Calado Campos Cerqueira Domingues Esteves Faria Félix Garcia Guerreiro Leal
        Leite Loureiro Macedo Maia Miranda Morais Moura Neto Nóbrega Patrício Paixão Pacheco
        Queirós Rebelo Sá Salgado Sampaio Seabra Sequeira Serrão Sobral Tomé Valente Vaz Veloso Vilela""",
    "francesi": """Martin Bernard Dubois Thomas Robert Richard Petit Durand Leroy Moreau Simon Laurent Lefebvre Michel
        Garcia David Bertrand Roux Vincent Fournier Morel Girard André Lefèvre Mercier Dupont Lambert Bonnet François
        Martinez Legrand Garnier Faure Rousseau Blanc Guérin Muller Henry Roussel Nicolas Perrin Morin Mathieu Clément
        Gauthier Dumont Lopez Fontaine Chevalier Robin Masson Sanchez Gérard Nguyen Boyer Denis Lemaire Duval Joly
        Gautier Roger Roche Roy Noël Meyer Lucas Meunier Jean Perez Marchand Dufour Blanchard Marie Barbier Brun
        Dumas Brunet Schmitt Leroux Colin Fernandez Pierre Renard Arnaud Rolland Caron Aubert Giraud Leclerc
        Vidal Bourgeois Renaud Lemoine Picard Gaillard Philippe Leclercq Lacroix Fabre Dupuis Olivier Rodriguez
        Da_Silva Hubert Louis Charles Guillot Rivière Le_Gall Guillaume Adam Rey Moulin Gonzalez Berger Lecomte
        Ménard Fleury Deschamps Carpentier Julien Benoît Paris Maillard Marchal Aubry Vasseur Le_Roux Renault
        Jacquet Collet Prévost Poirier Charpentier Royer Huet Baron Dupuy Pons Paul Laine Carré Breton Rémy
        Schneider Pelletier Lebrun Kerboriou Le_Bihan Tanguy Le_Goff Kervella Pellegrin Bouvier Lagarde Delmas
        Lebeau Cordier Besson Hamon Gilbert Tessier Chauvin Mallet Riviere Lemaitre Camus Bailly Hervé Barre""",
    "magrebini": """Benali Bensaïd Belkacem Boudjemaa Bouzid Brahimi Benyahia Bouaziz Chérif
        Haddad Hamdani Kaci Khelifi Mansouri Meziani Saïdi Zeroual Zerrouki
        Belhadj Benmansour Boukhari Chaouchi Djebbar Ferhat Hadjadj Kadri Lahcen Laribi
        Medjani Mokrani Rahmani Rezgui Sahli Tahrat Yahiaoui El_Amrani El_Idrissi El_Mansouri El_Haddadi
        Dirar
        Daoudi Benoun Haddadi Idrissi
        Naciri Rahimi Bennani Chraïbi Tazi Alaoui Bennis Hajji
        Ben_Youssef Haddadi
        Ben_Slimane Saad Touati
        Amrani Benjelloun Berrada Bouzidi Chakir El_Fassi Hamidi Kettani Lamrani Mekki Naji Ouazzani Rachidi Saidi Slaoui Tahiri Zaidi Ammari Belaid Boukhalfa Chikhi Derbal Ghanem Bouchama Mesbah Kerroum Bekkali Cherkaoui Filali Guerrouj Haddou Idrissi Jebli Lahlou Marzouki Ouali Sebti Tazi Yacoubi Zerhouni Ben_Amor Ben_Ali Trabelsi Gharbi Jlassi Hammami Mansouri Chaabane Dridi Sassi Mathlouthi Ferjani Ayari Bouguerra Belkhir""",
    "egiziani": """Abdelrahman Abdelaziz Abdelghani Abdelhamid Abdelmaksoud Abdelmonem Abdelsalam
        Fathy Gaber Gomaa Hamdy Hassan Ibrahim Kamal Mohsen Nasser Ragab Saber Salah
        Samir Soliman Tarek Zaki Ashraf Eid El_Sayed El_Said Fawzy
        Ghaly Hamed Hendawy Magdy Mansour Mostafa Rabia Ramadan Sherif Shoukry Tawfik Yasser
        Abdelaal Abdelwahab Afifi Allam Badawi Dawoud Farouk Fouad Galal Hafez Helmy Hosny Kandil Lotfy Maher Metwally Naguib Osman Rashad Rizk Sabry Shawky Shehata Tantawy Wagdy Zaghloul""",
    "africani_sen": """Diop Ndiaye Sarr Diallo Fall Sow Ba Gueye Faye Ndour Mbaye Seck Cissé Dieng Thiam Sy Kane
        Wade Niang Diouf Sene Ndao Diagne Diatta Badji Sané Mendy Gomis Sagna Coly Manga Sambou Tendeng Diédhiou
        Ciss Kouyaté Badiane Gassama Ndoye Diakhaté Mbengue Lô Samb Kébé Touré Diakité Camara Dramé""",
    "africani_mali": """Traoré Keïta Coulibaly Diarra Koné Doumbia Sissoko Sidibé Diakité Dembélé Kanouté Sangaré
        Camara Konaté Fofana Bagayoko Samassékou Haïdara Doucouré Diabaté Maïga Touré Dramé Niakaté Kouyaté Cissoko
        Sacko Sylla Soumaré Tounkara Diaby Konaté Kéita Dabo Bamba Bathily Dicko Guindo""",
    "africani_ci": """Koné Kouassi Kouamé Konan Yao N'Guessan Kouadio Bamba Touré Ouattara Coulibaly Diomandé
        Sangaré Koffi Doumbia
        Fofana Tapé Zié Bédi Dao Diallo Gnahoré Kanon Kouakou N'Dri
        Brou Dje Kra Tano Ahoussou Amani Assi Gbané Goli Kacou Lobognon Seka Yapo Zadi Zoro Aka Kouyo Ehui Gnaore Kassi Loukou Mel Ouédraogo Yéo Soro Silué""",
    "africani_centro": """Mbarga Ngando Atangana Ondoa
        Fai Moumi Tolo Kemen
        Abega Etoundi Essomba Mvondo Ndzana Owona Tchami Zoua Mulumba
        Lusamba
        Ngono Fouda Manga Mballa Ateba Ebode Essama Mbida Ndjock Ngah Nlend Onguéné Tsanga Zambo Bilong Mvogo Eboa Ekollo Tamba Njoh Nkeng Ngassa Kamga Tchoumi Djou Kabongo Kalonji Kasongo Ilunga Mukendi Tshimanga Ngoy Mbuyi Kabeya Lumbala Matondo Nsimba Makiadi Mpia Bokanga Makengo Nzuzi Bayindula Kiese Mabiala Muteba Lufuma Kanda Mukeba Tshilombo""",
    "nigeriani": """Okafor Okonkwo Adeyemi Eze Nwosu Okeke Obi Nwankwo Chukwu Okoro Onyekachi
        Ajayi Balogun Bassey Dennis
        Kalu Moses Musa Okoye Osayi Simon Adebayo Adekunle
        Adeleke Afolabi Ajibade Akinwale Alade Babatunde Bello Ogunleye Ogundipe Oladipo Olaniyan Oyelaran Salami
        Sodiq Taiwo Yusuf Abdullahi Aliyu Danjuma Garba Lawal Mohammed Sani Umar Usman Igwe Ugwu Nnadi
        Ezeh Anyanwu Chima Ebere Ibe Mba Obasi Ogbonna Onyeka Udeze Uche
        Achebe Agu Akpan Amadi Anozie Chukwuma Ekwueme Ezeani Ibekwe Ikenna Madu Nnaji Nwachukwu Obiora Odili Ojukwu Okafor Okeke Okpara Onyeama Oparah Orji Ugochukwu Ukeje Ezenwa Adewale Adeyinka Akinyemi Bamidele Fashola Ogunbanjo Oyebanji Adamu Bala Dauda Ibrahim Jibril Suleiman Tanko""",
    "ghanesi": """Mensah Asante Owusu Addo Boateng Appiah Amoah Agyemang Ankrah Annan Antwi Asamoah
        Badu Baffoe Bonsu Darko Donkor Frimpong Fosu Gyamfi Lamptey Nkansah
        Ofori Opoku Osei Quaye Sarpong Tetteh Yeboah Acheampong Adjei Afriyie Agyei Amankwah
        Ampofo Amponsah Asamoah Boakye Danso Dwamena Kotey Mintah Nyarko Oduro Okyere Quarshie
        Acquah Adomako Agyapong Amissah Antwi Arthur Asiedu Awuah Bekoe Boadu Dankwa Gyasi Kufuor Manu Nimo Nkrumah Obeng Ocran Oppong Owusu-Ansah Sackey Twum Wiredu Yamoah Yirenkyi""",
    "inglesi": """Smith Jones Taylor Brown Williams Wilson Johnson Davies Robinson Wright Thompson Evans Walker White
        Roberts Green Hall Wood Jackson Clarke Turner Hill Harris Cooper Ward Morris King Baker Harrison Morgan
        Allen James Lee Scott Phillips Watson Davis Parker Price Bennett Young Griffiths Mitchell Kelly Cook
        Carter Richardson Bailey Collins Bell Shaw Murphy Miller Cox Richards Marshall Anderson Simpson Ellis
        Adams Wilkinson Foster Chapman Powell Webb Rogers Gray Mason Hunt Campbell Matthews Owen Palmer Holmes
        Mills Barnes Knight Lloyd Butler Russell Barker Fisher Stevens Jenkins Murray Dixon Harvey Graham
        Pearson Fletcher Walsh Gibson Howard Andrews Stewart Elliott Reynolds Saunders Payne Fox Ford Pearce Day
        Brooks West Lawrence Cole Atkinson Bradley Spencer Gill Dawson Ball Burton O'Brien Watts Rose Booth
        Perry Ryan Grant Wells Armstrong Francis Rees Hayes Hart Hudson Newman Barrett Webster Hunter Gregory
        Carr Lowe Page Marsh Riley Dunn Woods Parsons Berry Stone Reid Holland Hawkins Harding Porter Robertson
        Newton Oliver Reed Kennedy Williamson Bird Gardner Dean Lane Cooke Bates Henderson Parry Burgess Bishop
        Walton Burns Nicholson Shepherd Ross Cross Long Freeman Warren Nicholls Hamilton Byrne Sutton McDonald
        Yates Hodgson Robson Curtis Hopkins O'Connor Harper Coleman Watkins Moss McCarthy Chambers O'Neill
        Griffin Sharp Hardy Wheeler Potter Osborne Johnston Gordon Doyle Wallace George Jordan Hutchinson Rowe
        Burke May Pritchard Gilbert Willis Higgins Read Whitehouse Barlow Bentley Blackwell Bowden Brennan
        Chadwick Coates Drinkwater Eastwood Fairbrother Greenwood Hargreaves Ingham Kershaw Lockwood Mellor
        Ogden Pickering Ramsbottom Sowerby Thornton Utley Wainwright Whittaker""",
    "africani_ing": """Adebayo Okonkwo Mensah Ogunbiyi Afolabi Eze Nwachukwu Boateng Owusu Amoah Ofori Asante Sarpong
        Akinola Oduya Adeniran Okoro Ugochukwu Ojo Bamgboye Ekwueme Okafor Odubeko Ilesanmi Anang Agyei
        Adeyemi Bello Danso Kamara Koroma Sesay Turay Conteh Bangura Fofanah Musa Lawal""",
    "scozzesi": """McDonald MacLeod McKenzie MacKay McLean Campbell Stewart Robertson Thomson Anderson Murray
        Ross Paterson Fraser Mitchell Watson Morrison Henderson Kerr Duncan Ferguson Cameron Hamilton Graham
        Johnston Grant Reid Sinclair Buchanan Crawford Drummond Gilmour Kennedy Lindsay Munro Ogilvie Rankin Tait
        Urquhart Wallace McAllister McCall McCann McCulloch McDermott McFadden McGinn McGregor McInnes McIntyre
        McKay McKinnon McLaren McLeish McManus McNab McNeil McPherson MacDougall MacGillivray MacInnes
        MacIntosh MacPhail MacRae Baird Barr Boyd Brodie Christie Cowie Dunbar Forsyth Gallacher Hendry
        Irvine Kinnear Laidlaw Lennox Mackie Mair Naismith Nisbet Turnbull Wylie Young""",
    "irlandesi": """Murphy Kelly O'Sullivan Walsh Smith O'Brien Byrne Ryan O'Connor O'Neill O'Reilly Doyle McCarthy
        Gallagher O'Doherty Kennedy Lynch Murray Quinn Moore McLaughlin O'Carroll Connolly Daly O'Connell Wilson
        Dunne Brennan Burke Collins Campbell Clarke Johnston Hughes O'Farrell Fitzgerald Brown Martin Maguire Nolan
        Flynn Thompson O'Callaghan O'Donnell Duffy O'Mahony Boyle Healy O'Shea White Sweeney Hayes Kavanagh Power
        McGrath Moran Brady Stewart Casey Foley Fitzpatrick O'Leary McDonnell MacMahon Donnelly Regan Donovan Burns
        Flanagan Mullan Barry Kane Robinson Cunningham Griffin Kenny Sheehan Ward Whelan Lyons Reid Graham Higgins
        Cullen Keane Hegarty Coleman Egan Cleary Coyle Keogh""",
    "gallesi": """Jones Williams Davies Evans Thomas Roberts Hughes Lewis Morgan Griffiths Edwards Owen Rees
        Price Jenkins Lloyd Powell Pritchard Parry Howells Bowen Hopkins Llewellyn Vaughan Pugh Probert Prosser
        Pryce Gwynne Meredith Morris James Phillips Watkins Harries Bevan Beddow Cadwallader Cledwyn Gethin Glyn
        Gruffydd Lewis Maddox Mostyn Rhys Wynne Ellis Ambrose Dafis Ifans Ieuan Penhaligon""",
    "americani": """Smith Johnson Williams Brown Jones Miller Davis Wilson Anderson Taylor Thomas Moore Martin
        Jackson Thompson White Harris Clark Lewis Robinson Walker Young Allen King Wright Scott Hill Green Adams
        Baker Nelson Carter Mitchell Roberts Turner Phillips Campbell Parker Evans Edwards Collins Stewart Morris
        Murphy Cook Rogers Morgan Cooper Peterson Bailey Reed Kelly Howard Cox Ward Richardson Watson Brooks Wood
        James Bennett Gray Hughes Price Sanders Myers Long Ross Foster Powell Jenkins Perry Russell Sullivan Bell
        Coleman Butler Henderson Barnes Fisher Vasquez Ramirez Gonzalez Hernandez Lopez Rodriguez
        Adams Robinson Zimmerman Turner
        Morris Bradley Howard
        Acosta Ferreira Wright Ledesma Cardoso Kowalski Novak Schultz Becker
        Fischer Weber Wagner Schneider Klein Shea Lund Hendricks Vines Glad Holmes
        Hoffman Bauer Kowalczyk Sullivan Gallagher Doyle O'Brien Rossi Marino Ortega Castillo Flores Rivera Morales Jenkins Hayes Graham Wallace Simmons Burke Kim Nguyen Patel""",
    "tedeschi": """Müller Schmidt Schneider Fischer Weber Meyer Wagner Becker Schulz Hoffmann Schäfer Koch Bauer
        Richter Klein Wolf Schröder Neumann Schwarz Zimmermann Braun Krüger Hofmann Hartmann Lange Schmitt Werner
        Schmitz Krause Meier Lehmann Schmid Schulze Maier Köhler Herrmann König Walter Mayer Huber Kaiser Fuchs
        Peters Lang Scholz Möller Weiß Jung Hahn Schubert Vogel Friedrich Keller Günther Frank Berger Winkler Roth
        Beck Lorenz Baumann Franke Albrecht Schuster Simon Ludwig Böhm Winter Kraus Martin Schumacher Krämer Vogt
        Stein Jäger Otto Sommer Groß Seidel Heinrich Brandt Haas Schreiber Graf Schulte Dietrich Ziegler Kuhn Kühn
        Pohl Engel Horn Busch Bergmann Thomas Voigt Sauer Arnold Wolff Pfeiffer Hesse Ernst Brinkmann Breuer Gerber
        Hanke Henning Hinz Hummel Jansen Kessler Kirchner Kramer Kunze Lindner Löffler Lutz Marx Michel Nagel
        Oswald Paulsen Reuter Riedel Ritter Sander Scherer Seifert Sievers Stark Steiner Thiel Ullrich Vetter
        Wendt Westermann Wiegand Witt Zander Baumgartner Gruber Pichler Steiner Moser Mayr Leitner Wimmer
        Egger Lechner Brunner Auer Aigner Grabner Schwab Hölzl Zeller
        Akgün Yıldız Özdemir Demir Kaya Çelik Aydın Polat Arslan Kovačević Jovanović Nowak Kowalski""",
    "olandesi": """de_Jong Jansen de_Vries van_den_Berg van_Dijk Bakker Janssen Visser Smit Meijer de_Boer Mulder
        de_Groot Bos Vos Peters Hendriks van_Leeuwen Dekker Brouwer de_Wit Dijkstra Smits de_Graaf van_der_Meer
        van_der_Linden Kok Jacobs de_Haan Vermeulen van_den_Heuvel van_der_Veen van_den_Broek de_Bruijn de_Bruin
        van_der_Heijden Schouten van_Beek Willems van_Vliet van_de_Ven Hoekstra Maas Verhoeven Koster van_Dam
        van_der_Wal Prins Blom Huisman Peeters de_Jonge Kuipers van_Veen Post Kuiper Veenstra Kramer van_den_Brink
        Scholten van_Wijk Postma Martens Vink de_Ruiter Timmermans Groen Gerritsen Jonker van_Loon Boer van_der_Velde
        Willemsen Smeets de_Lange de_Vos Bosch van_Dongen Schipper de_Koning van_der_Laan Koning van_der_Velden
        Driessen van_Doorn Hermans Evers van_den_Bosch van_der_Meulen Hofman Bosman Wouters Sanders Verbeek
        Molenaar Kroon Wijnberg
        Simons Lang
        Winter
        Pinas Wijngaarde Linger Sabajo Plet Brunings Nelom Ooft Esajas Fränkel Doornbusch Oosterhuis Haverkamp Brinkhorst van_Rijn van_Os Ruiter Vermeer Lammers Dijkman""",
    "fiamminghi": """Peeters Janssens Maes Jacobs Mertens Willems Claes Goossens Wouters De_Smet
        Hermans Van_Damme Michiels Vermeulen De_Clercq Pauwels Van_de_Velde Martens Declercq Smets
        Aerts Verstraete Desmet Coppens De_Backer Segers Cools Wauters Verhaegen Van_Hecke Van_Acker Bogaert
        Verbeke Stevens Huysmans Vandenberghe Vanhoutte
        Dewaele Dierckx Goethals Haesevoets Lemmens Moens Nuyts Raes Thys
        Van_Hoey Wuyts
        Claessens Peetermans Van_Laere Vandamme Verlinden De_Meyer Van_Dyck Coolen Swinnen Vranckx Hendrickx Lenaerts Mertens Geerts Van_Gorp Bosmans Daems Van_Loock Van_Hove Deprez""",
    "svedesi": """Andersson Johansson Karlsson Nilsson Eriksson Larsson Olsson Persson Svensson Gustafsson
        Pettersson Jonsson Jansson Hansson Bengtsson Jönsson Lindberg Jakobsson Magnusson Olofsson Lindström
        Lindqvist Lindgren Axelsson Berg Bergström Lundberg Lind Lundgren Lundqvist Mattsson Berglund Fredriksson
        Sandberg Henriksson Forsberg Sjöberg Wallin Engström Eklund Danielsson Lundin Håkansson Björk Bergman
        Gunnarsson Holm Wikström Samuelsson Isaksson Fransson Bergqvist Nyström Holmberg Arvidsson Löfgren
        Söderberg Nyberg Blomqvist Claesson Nordström Mårtensson Lundström Viklund Björklund Eliasson Pålsson
        Berggren Sandström Lund Nordin Ström Åberg Hermansson Ekström Holmgren Sundberg Hedlund Dahlberg Hellström
        Sjögren Abrahamsson Falk Öberg Hedberg
        Holmqvist Lindell Ahlström Sundqvist Åkesson Wernersson Strömberg Bergkvist Ljungberg Ekholm""",
    "danesi_norvegesi": """Jensen Nielsen Hansen Pedersen Andersen Christensen Larsen Sørensen Rasmussen
        Jørgensen Petersen Madsen Kristensen Olsen Thomsen Christiansen Poulsen Johansen Møller Mortensen Knudsen
        Jakobsen Mikkelsen Frederiksen Lauritsen Henriksen Laursen Schmidt Kjær Dalsgaard Wind
        Skov Vestergaard Nørgaard
        Berntsen Johnsen Karlsen Haugen Hagen Johannessen Andreassen Jacobsen Halvorsen Jørgensen Kristiansen
        Solberg Eriksen Berg Strand Bakken Lunde Moen Iversen Holm Berge
        Strandberg Wolfe Hauge Pedersen Brekke Dahl Myhre Tangen
        Bach Bjerregaard Dam Fog Holst Juhl Kirk Krogh Lykke Mathiesen Nygaard Ravn Steffensen Thygesen Vinther Haaland Nilsen Aasen Bjørnstad Fjeld Grønnevik Hovland Kvalheim Lie Nygård Rønning Sæther Tveit Vik Aas""",
    "finlandesi": """Korhonen Virtanen Mäkinen Nieminen Mäkelä Hämäläinen Laine Heikkinen Koskinen Järvinen
        Lehtonen Lehtinen Saarinen Salminen Heinonen Niemi Heikkilä Kinnunen Salonen Turunen Salo Laitinen Tuominen
        Rantanen Karjalainen Jokinen Mattila Savolainen Lahtinen Ahonen
        Hakala Halonen Hirvonen Huttunen Kettunen Koivisto Lindholm Manninen Nurmi Ojala Peltonen Rautio Räsänen Ruotsalainen Seppälä Toivonen Valtonen Vesterinen""",
    "islandesi": """Gunnarsson Jónsson Sigurðsson Guðmundsson Einarsson Kristjánsson Ólafsson Magnússon Stefánsson
        Björnsson Helgason Arnarson Hannesson Birkisson Aronsson Rúnarsson Kárason Ragnarsson Harðarson Jóhannsson
        Alfreðsson Viðarsson Arason Hólmarsson Sverrisson Arnórsson Ísaksson Andrason Jökulsson Hákonarson Þórisson
        Atlason Egilsson Logason Hlynsson Daníelsson Brynjarsson Óskarsson Valsson Teitsson Pálsson Hilmarsson
        Sigurjónsson Bjarnason Finnbogason Gylfason Haraldsson Ingason Karlsson Þorsteinsson""",
    "slavi_sud": """Horvat Kovačević Babić Marić Jurić Novak Kovačić Knežević Vuković Marković Petrović Matić
        Tomić Pavlović Božić Blažević Grgić Pavić Radić Perić Kovač Šarić Lovrić Vidović Perković Popović Bošnjak
        Jukić Barišić Mandić
        Jakić
        Jovanović Nikolić Ilić Đorđević Stojanović Milošević Lazić Ristić Stanković Kostić Mitrović Živković
        Ivanović Lukić Đukić Milić Radovanović Simić Pantić Savić Milovanović Stojković Vasić Tadić Gudelj
        Milenković Mitrović Pavlović Lukić Živković Grujić Babić
        Rajković Mladenović Zukić Bešić
        Hodžić Hasanović Mujić Alić Selimović Demirović Tahirović
        Delić Omerović Kurtić
        Antić Bašić Bilić Čolak Delić Galić Grbić Ivić Jelić Kalinić Lončar Matković Mikulić Nemeth Pejić Rašić Šimić Topić Vukić Zelić Bogdanović Ćirić Despotović Filipović Gajić Janković Kecman Lalić Marjanović Nedeljković Obradović Petković Radosavljević Sekulić Todorović Vučković Žigić""",
    "sloveni": """Novak Horvat Kovačič Krajnc Zupančič Potočnik Kovač Mlakar Kos Vidmar Golob Turk Kralj Zupan
        Bizjak Hribar Korošec Rozman Kotnik
        Mlakar Zalokar Horvat Gorenc Pečar
        Bergant Cerar Dolenc Ferk Grošelj Jereb Kastelic Lesjak Medved Pirc Rupnik Šuštar Tomažič Vrhovnik Zorman Žagar""",
    "polacchi": """Nowak Kowalski Wiśniewski Wójcik Kowalczyk Kamiński Lewandowski Zieliński Szymański Woźniak
        Dąbrowski Kozłowski Jankowski Mazur Wojciechowski Kwiatkowski Krawczyk Kaczmarek Piotrowski Grabowski
        Zając Pawłowski Michalski Król Wieczorek Jabłoński Wróbel Nowakowski Majewski Olszewski Stępień Malinowski
        Jaworski Adamczyk Dudek Nowicki Pawlak Górski Witkowski Walczak Sikora Baran Rutkowski Michalak Szewczyk
        Ostrowski Tomaszewski Pietrzak Marciniak Wróblewski Zalewski Jakubowski Jasiński Zawadzki Sadowski Bąk
        Chmielewski Włodarczyk Borkowski Czarnecki Sawicki Sokołowski Urbański Kubiak Maciejewski Szczepański
        Kucharski Wilk Kalinowski Lis Mazurek Wysocki Adamski Kaźmierczak Wasilewski Sobczak Czerwiński Andrzejewski
        Cieślak Głowacki Zakrzewski Kołodziej Sikorski Krajewski Gajewski Szulc Szymczak Baranowski Laskowski""",
    "cechi": """Novák Svoboda Novotný Dvořák Černý Procházka Kučera Veselý Horák Němec Pokorný Marek Pospíšil Hájek
        Jelínek Král Růžička Beneš Fiala Sedláček Doležal Zeman Kolář Navrátil Čermák Vaněk Urban Blažek Kříž
        Kovář Bartoš Vlček Polák Musil Kopecký Šimek Konečný Malý Holub Štěpánek Kadlec Matoušek Soukup
        Král
        Horváth Kováč Varga Tóth Nagy Baláž Szabó Molnár Lukáč Hudák Kollár
        Bureš Čech Dostál Fiala Hanák Jiráček Kadeřábek Lukeš Malina Nedvěd Ondráček Pavlík Rada Sláma Tichý Vacek Bednár Ďuriš Gregor Hrubý Kucharčík Mráz Nemec Pavlov Rusnák Šimko""",
    "ungheresi": """Nagy Kovács Tóth Szabó Horváth Varga Kiss Molnár Németh Farkas Balogh Papp Takács Juhász Lakatos
        Mészáros Oláh Simon Rácz Fekete Szilágyi Török Fehér Balázs Gál Kis Szűcs Kocsis Pintér Fodor Orsós Szalai
        Magyar Hegedűs Bíró Vincze Szőke
        Varga
        Antal Bakos Csizmadia Deák Erdős Gombos Halász Illés Jakab Katona Lengyel Major Pásztor Rigó Sándor Szekeres Tamás Vass""",
    "rumeni": """Popescu Ionescu Popa Pop Radu Dumitru Stan Stoica Gheorghe Matei Ciobanu Rusu Munteanu Constantin
        Moldovan Mihai Dinu Florea Lazăr Ene Tudor Marin Dobre Barbu Nistor Cristea Toma Mocanu Neagu Diaconu
        Lupu Ilie Oprea Voicu Dragomir Stanciu Sandu Coman Nicolae Ursu Andrei Grigore Mitrea Tănase Răducanu
        Marinescu Dumitrescu Petrescu Georgescu Stănescu Vasilescu Niculescu Mănescu Stanciu
        Marin Coman Nicolescu
        Avram Bălan Chiriac Croitoru Enache Ghiță Iordache Manea Moraru Neagoe Pavel Roman Sârbu Tănase Vlad Zamfir""",
    "bulgari": """Ivanov Georgiev Dimitrov Petrov Nikolov Hristov Stoyanov Todorov Iliev Angelov Atanasov Vasilev
        Petkov Kolev Yordanov Marinov Popov Stefanov Mihaylov Krastev Kostov Mitev Dimov Pavlov Genchev Bozhinov
        Tsvetkov Minchev Penev Hristov Iliev
        Aleksandrov Bonev Draganov Enchev Gospodinov Kirilov Lazarov Nenov Rusev Simeonov Tonev Zhelev""",
    "greci": """Papadopoulos Papadakis Georgiou Nikolaidis Oikonomou Konstantinidis Papageorgiou Vasileiou
        Ioannidis Christodoulou Karagiannis Dimitriou Pappas Athanasiou Antoniou Makris Alexiou Panagiotopoulos
        Theodorou Pavlidis
        Kostopoulos Nikolaou Stavrou Michailidis Anagnostou Lamprou Spanos Karalis Vlachos Galanis Kallis Zervas Raptis Sideris Doukas Mavridis Kyriakidis Triantafyllou Christou Petridis Stathopoulos Kontos Katsaros Laskaris Moraitis Bakalis Panagiotou Tsakiris Voulgaris Xanthopoulos Zografos Pavlou Giannakopoulos""",
    "turchi": """Yılmaz Kaya Demir Şahin Çelik Yıldız Yıldırım Öztürk Aydın Özdemir Arslan Doğan Kılıç Aslan
        Çetin Kara Koç Kurt Özkan Şimşek Polat Korkmaz Karaca Erdoğan Güneş Aksoy Akın Tekin Uçar Kaplan Bulut
        Ünal Özer Turan Bozkurt Ateş Güler Sönmez Keskin Akbaş Yavuz Toprak Çakır Ekinci Kocaman
        Akgün
        Karaman Kutlu Çakır Özcan Yüksek Bayram Uzun Erkin
        Acar Altun Avcı Balcı Başaran Çınar Duman Erdem Gök Gündoğdu Işık Karakaya Kılınç Oral Özbek Sarı Tan Yalçın Yüce""",
    "russi": """Ivanov Smirnov Kuznetsov Popov Vasiliev Petrov Sokolov Mikhailov Novikov Fyodorov Morozov Volkov
        Alekseev Lebedev Semyonov Yegorov Pavlov Kozlov Stepanov Nikolaev Orlov Andreev Makarov Nikitin Zakharov
        Zaitsev Solovyov Borisov Yakovlev Grigoriev Romanov Vorobyov Sergeev Kuzmin Frolov Aleksandrov Dmitriev
        Korolev Gusev Kiselev Ilyin Maksimov Polyakov Sorokin Vinogradov Kovalev Belov Medvedev Antonov Tarasov
        Zhukov Baranov Filippov Komarov Davydov Belyaev Gerasimov Bogdanov Osipov Sidorov Matveev Titov Markov
        Mironov Krylov Kulikov Karpov Vlasov Melnikov Denisov Gavrilov Tikhonov Kazakov Afanasiev
        Abramov Belousov Chernov Fomin Gorshkov Kalinin Lazarev Nazarov Panov Rodionov Shirokov Trofimov Usov Yakushev Zuev""",
    "ucraini": """Shevchenko Kovalenko Bondarenko Tkachenko Kravchenko Oliynyk Shevchuk Koval Polishchuk Bondar
        Tkachuk Moroz Marchenko Lysenko Rudenko Savchenko Petrenko Kovalchuk Klymenko Pavlenko Melnyk Boyko
        Kravchuk Ponomarenko Yakovenko Levchenko Kharchenko Sydorenko Karpenko Vasylenko Kozak
        Bondarenko
        Antonenko Didenko Fedorenko Hrytsenko Ivanenko Kostenko Lytvynenko Moskalenko Naumenko Ostapenko Prykhodko Romanenko Semenenko Tymoshenko Yurchenko Zakharchenko""",
    "giapponesi": """Sato Suzuki Takahashi Tanaka Watanabe Ito Yamamoto Nakamura Kobayashi Kato Yoshida Yamada
        Sasaki Yamaguchi Matsumoto Inoue Kimura Hayashi Shimizu Yamazaki Mori Abe Ikeda Hashimoto Yamashita
        Ishikawa Nakajima Maeda Fujita Ogawa Goto Okada Hasegawa Murakami Kondo Ishii Saito Sakamoto Endo Aoki
        Fujii Nishimura Fukuda Ota Miura Fujiwara Okamoto Matsuda Nakagawa Nakano Harada Ono Tamura Takeuchi
        Kaneko Wada Nakayama Ishida Ueda Morita Hara Shibata Sakai Kudo Yokoyama Miyazaki Miyamoto Uchida Takagi
        Ando Taniguchi Ohno Maruyama Imai Takada Fujimoto Takeda Murata Ueno Sugiyama Masuda Sugawara Hirano
        Otsuka Chiba Kubo Matsui Iwasaki Sakurai Kinoshita Noguchi Matsuo Kikuchi Nomura Arai Sano Kojima
        Kumagai Furukawa Mizuno Higuchi Yano Tsuchiya Morita
        Maeda Ueda Ito Nakamura Taniguchi
        Aizawa Fujisawa Hamada Hirose Ichikawa Kawasaki Kitamura Koga Matsushita Nagai Nishida Okubo Sakata Shiraishi Tsuda Yamane""",
    "coreani": """Kim:21 Lee:15 Park:8 Choi:5 Jung:4 Kang:2.5 Cho:2 Yoon:2 Jang:2 Lim:2 Han:1.5 Oh:1.5 Seo:1.5
        Shin:1.5 Kwon:1.3 Hwang:1.3 Ahn:1.2 Song:1.1 Jeon:1.1 Hong:1 Yoo:1 Ko:0.9 Moon:0.9 Yang:0.9 Son:0.9 Bae:0.8
        Baek:0.8 Heo:0.7 Nam:0.6 Noh:0.6 Ha:0.5 Kwak:0.4 Seong:0.4 Cha:0.4 Joo:0.4 Woo:0.4 Min:0.4 Ryu:0.4 Na:0.3
        Jin:0.3 Ji:0.3 Eom:0.3 Byun:0.3 Gu:0.3 Hyun:0.2 Um:0.2 Paik:0.2""",
    "australiani": """Smith Jones Williams Brown Wilson Taylor Johnson White Martin Anderson Thompson Nguyen
        Thomas Walker Harris Lee Ryan Robinson Kelly King Davis Wright Evans Roberts Green Hall Wood Jackson Clarke
        Mitchell Hughes Edwards Murphy Campbell Stewart McDonald Morris Cooper Ward
        Wright Ryan
        Russo Romano Costa Papadopoulos Kovačević Ali Singh Chen Wong Hussein Deng Garang Majok Bol Akec O'Connor Mackay Fraser Henderson Douglas Reid Lawson Cameron Sinclair Pearce Kennedy Hayes""",
    "persiani": """Rezaei Hosseini Mohammadi Ahmadi Karimi Jafari Rahimi Mousavi Sadeghi Hashemi Ghasemi Nazari Moradi
        Ebrahimi Kazemi Mahdavi Rostami Shahbazi Abbasi Tavakoli Bagheri Salehi Amiri Ansari Asadi Darvishi
        Faraji Ghaffari Hamidi Heidari Jalali Kamali Khalili Mirzaei Nouri Rahmani Sharifi Soltani Taheri
        Yazdani Zare Alipour Gholizadeh Hosseinzadeh Mohammadpour Esmaeili Fazeli Kiani Mansouri Najafi Parvizi
        Safari Shirazi Zamani Bahrami Dehghan Ghorbani Javadi Kashani Noroozi""",
    "arabi": """Al-Shahrani Al-Faraj Al-Qahtani Al-Ghamdi Al-Otaibi Al-Harbi Al-Zahrani Al-Malki Al-Shehri Al-Mutairi
        Al-Anazi Al-Juhani Al-Amri Al-Saadi Al-Hajri Al-Kuwari Al-Marri Al-Sulaiti Al-Rawi Al-Obaidi Al-Saeed
        Al-Hamdan Al-Sahafi Al-Shamrani Al-Abed Al-Tamimi Al-Jubouri Al-Ani Al-Rashidi Al-Subaie Al-Dosari
        Al-Khaldi Al-Yami Al-Hazmi Al-Bishi Al-Asmari Al-Muwallad Al-Khalifa Al-Mansoori Al-Hammadi Kadhim
        Jassim Abbas Salman Ismail Kareem Hamza Saleh Mahmoud Nasser""",
    "sudafricani": """Mokoena Nkosi Dlamini Ndlovu Khumalo Zungu Mthembu Molefe Mahlangu Sithole Ngcobo Masilela Modiba
        Mokwena Maluleke Mabunda Shabalala Tau Zwane Hendricks Jacobs Adams Petersen Van_Wyk Botha Pienaar
        Du_Preez Coetzee Fortune Booth Phiri Morena Kekana Makhubela Mashego Mbatha Mudau Ngobeni Serero
        Tshabalala Xulu Mabaso Mkhize Ntuli Zulu Cele Gumede Hlongwane Majola Ngubane Radebe Williams Daniels
        Abrahams Arendse Fredericks Isaacs Solomons""",
    "ebrei": """Cohen Levi Mizrahi Peretz Biton Dahan Avraham Friedman Azoulay Malka Katz Ben-Haim Gabay Ohana Shalom
        Turgeman Dasa Glazer Haziza Solomon Weissman Amar Ben-David Ben-Shimon Edri Elbaz Gold Goldberg Harush
        Klein Levy Mor Navon Rosenberg Segal Shapira Shitrit Tzur Vaknin Yosef Zohar Abergel Asulin Barda""",
    "albanesi": """Hoxha Berisha Krasniqi Gashi Shala Kelmendi Morina Bytyqi Rexhepi Hasani Ahmeti Islami Osmani Sylejmani
        Veseli Zeneli Daku Ramadani Mehmeti Dervishi Leka Prifti Kola Gjoka Marku Pepa Dushku Shehu Lika Cela
        Hajdari Bardhi Muça Tahiri Haxhiu Zeka Rama Spahiu Basha Meta Sadiku Peci Kastrati Ademi Aliu Bekteshi
        Demiri Halimi Jashari Kryeziu Limani Musliu Qerimi Rrahmani Salihu Thaçi Ymeri""",
    "georgiani": """Beridze Kapanadze Gelashvili Lomidze Tsiklauri Kiknadze Mchedlishvili Abuladze Maisuradze Nozadze
        Chikovani Japaridze Kharaishvili Jgerenaia Kvirikashvili Gogoladze Bakradze Chkheidze Dolidze Gabelaia
        Gvaramia Janelidze Khutsishvili Kobakhidze Lortkipanidze Melia Natsvlishvili Papava Shengelia Tabatadze
        Tsertsvadze Zhvania Gogichaishvili Buadze Mekvabishvili Bregvadze Chanturia Dvali Gigauri Kakabadze
        Khmaladze Lobjanidze Makharadze Nadiradze Okriashvili Putkaradze Sikharulidze Tsintsadze""",
    "macedoni": """Nikolovski Stojanovski Trajkovski Ristovski Velkoski Gjorgjevski Angelovski Bardovski Dimovski
        Gjorgievski Ilievski Jovanovski Kostovski Lazarevski Markovski Mitrevski Naumovski Petrovski Sazdovski
        Spasovski Stojkovski Todorovski Velkovski Zdravevski Atanasovski Bojadziski Cvetanovski Damjanovski
        Gligorov Hristovski Kocevski Manevski Nestorovski Panovski Ristevski Stefanovski Trajanovski Zlatkovski
        Ademi Bejtulai Iseni Murati Rashiti Selmani Shabani""",
    "cinesi": """Wang:4 Li:4 Zhang:4 Liu:3 Chen:3 Yang:2 Zhao:2 Huang:2 Zhou:2 Wu:2 Xu:1.5 Sun:1.5 Hu:1.2 Zhu:1.2 Gao:1.2
        Lin:1.2 He:1.2 Guo:1.2 Ma:1.2 Luo Liang Song Zheng Xie Han Tang Feng Yu Dong Xiao Cheng Cao Yuan Deng Fu
        Shen Zeng Peng Lu Su Jiang Cai Jia Ding Wei Xue Ye Yan Pan Du Dai Xia Zhong Tian Ren Fan Fang Shi Yao
        Tan Liao Zou Xiong Jin Hao Kong Bai Cui Kang Mao Qiu Qin Gu Hou Shao Meng Long Wan Duan Lei Qian Yin Yi
        Chang Qiao Lai Gong Wen""",
    "haitiani": """Pierre Jean-Baptiste Joseph Louis Charles Saint-Fleur Désir Étienne Alcéus Belfort Placide Augustin
        Arcus Bazile Lafortune Fils-Aimé Noël Cadet Duverger Exantus Guerrier Jean-Louis Dorsainvil Saint-Louis
        Lamour Théodore Jérôme Delva Chéry Sanon Mompremier Valcourt Toussaint Bien-Aimé Michel Dumas Célestin""",
    "guineani": """Camara Sylla Diallo Bah Soumah Kouyaté Barry Condé Keita Touré Cissé Konaté Sow Bangoura Fofana Kaba
        Doumbouya Kanté Sakho Yattara Traoré Kamano Guilavogui Diakhaby Fadiga""",
    "burkinabe": """Ouédraogo Traoré Sawadogo Kaboré Compaoré Zongo Ouattara Sanou Bationo Bamogo Dabo Diallo Guira Ilboudo
        Konaté Nikiéma Ouaré Sangaré Simporé Tapsoba Yaméogo Zerbo Belem Kondombo""",
    "togolesi": """Agbo Akakpo Amouzou Assogba Ayité Dogbe Fiawoo Gbadoe Kpodar Lawson Mensah Sossou Tchalla Zinsou Atakora
        Bossou Djené Kodjo Laba Mivedor Nibombé Ouro-Akoriko Placca Tchakei""",
    "gabonesi": """Obiang Nguema Ndong Mba Ondo Ella Ovono Moubamba Ecuele Manga Ondoua Mboumba Nzigou Mintsa Allogo Biyogo
        Engonga Mbina Mouandza Ndong-Mba Oyono Zue Moussavou Nzamba Koumba""",
}.items()}


# ------------------------------------------------------------------ parco nomi del basket (LEG027)
# Per i giocatori e i tecnici inventati servono migliaia di nomi diversi, quasi due terzi americani: gli elenchi
# americani sono rifatti (con i nomi afroamericani, che mancavano), quelli dei paesi del basket allargati, e ci sono
# gli elenchi dei paesi che mancavano (Lituania, Lettonia, Estonia, Sud Sudan, Caraibi ispanici, Armenia…).

def _unisci(voci, testo):
    """Aggiunge a un elenco le voci nuove del testo (quelle già presenti non si ripetono)."""
    presenti = {v for v, _ in voci}
    return voci + [x for x in _elenco(testo) if x[0] not in presenti]


# nomi propri rifatti (americani) o nuovi per il basket: prendono il posto di quelli del calcio
_NOMI_BASKET = {
    "americani": """Michael:3 James:3 John:2 Robert:2 David:2 William:2 Christopher:2 Matthew:2 Joshua:2
    Andrew:2 Daniel:2 Anthony:2 Kevin:2 Brandon:2 Ryan:2 Justin:2 Tyler:2 Eric:1.5 Jason:1.5 Brian:1.5 Mark:1.5
    Aaron Adam Adrian Alan Alec Alex Alexander Allen Alvin Andre Andy Austin Avery Barry Beau Ben Benjamin Bennett
    Billy Blake Bo Bobby Brad Bradley Brady Brendan Brent Brett Brock Brooks Bruce Bryce Bryson Byron Caleb Calvin
    Cameron Carl Carlton Carson Carter Casey Chad Chance Chandler Charles Charlie Chase Chris Christian Clark Clay
    Clayton Clint Clinton Cody Colby Cole Colin Collin Connor Corey Cory Craig Curtis Dale Dallas Dalton Damon Dan
    Dane Danny Darren Dave Dean Dennis Derek Devin Dexter Dillon Dominic Don Donald Donovan Doug Douglas Drake Drew
    Duane Dustin Dwight Dylan Earl Easton Eddie Edward Eli Elijah Elliott Ellis Emmett Ernest Ethan Eugene Evan
    Everett Floyd Forrest Frank Franklin Fred Freddie Gabe Gabriel Garrett Gary Gavin Gene George Gerald Glen Glenn
    Gordon Grady Graham Grant Grayson Greg Gregory Griffin Hal Hank Harold Harrison Harry Harvey Hayden Henry Herb
    Howard Hudson Hunter Ian Isaac Isaiah Ivan Jack Jackson Jacob Jake Jameson Jared Jasper Jay Jeff Jeffrey
    Jeremiah Jeremy Jerome Jerry Jesse Jim Jimmy Joe Joel Joey Johnny Jon Jonah Jonathan Jordan Joseph Josh Josiah
    Julian Kane Keith Kelly Ken Kendall Kenneth Kenny Kent Kirk Kurt Kyle Lance Landon Lane Larry Lawrence Lee Leo
    Leon Leonard Levi Lewis Liam Lincoln Logan Lonnie Louis Lucas Luke Luther Lyle Mack Malcolm Marcus Marshall
    Martin Marvin Mason Matt Max Maxwell Melvin Micah Mike Miles Milo Mitch Mitchell Morgan Nate Nathan Nathaniel
    Neal Neil Nelson Nicholas Nick Noah Nolan Norman Oliver Oscar Owen Parker Patrick Paul Perry Pete Peter Phil
    Phillip Pierce Preston Quentin Quinn Ralph Randall Randy Ray Raymond Reed Reese Reid Rex Rhett Richard Rick
    Ricky Riley Rob Rodney Roger Roland Ron Ronald Ronnie Ross Roy Russell Sam Samuel Sawyer Scott Sean Seth Shane
    Shawn Sidney Silas Simon Spencer Stan Stanley Stephen Steve Steven Stuart Ted Terry Theo Thomas Tim Timothy
    Toby Todd Tom Tommy Tony Travis Trent Trevor Troy Tucker Vance Vaughn Vernon Victor Vince Vincent Wade Walker
    Wallace Walter Warren Wayne Wes Wesley Will Willie Wyatt Zach Zachary Zane Tanner Hunter Brenden Weston Paxton
    Garrison Jaxon Kellen Kolby Landry Lawson Maddox Reggie Ryder Sterling Tate Thad Trace Tripp Wiley""",
    "afroamericani": """Ahmad Akeem Alonzo Amari Andre:2 Antoine Antwan Antwon Ashton Bakari Bryant
    Cedric Chauncey Cornell Corey Cortez Damarcus Damian Damien Damon Dante:2 Darian Darius:2 Darnell Darrell
    Darren Darryl Dashawn Davion Davon Dayvon Dejuan Delonte DeAndre:2 DeAngelo DeMarco DeMarcus Demario Demetrius
    Demond Denzel Deon Deonte Derrick:2 Deshawn:2 Desmond Devante Devin Devon Devontae Dewayne Donte Dorian
    Dwayne:2 Elgin Elton Fredrick Isaiah:2 Jabari Jahlil Jaheim Jahmal Jakari Jalen:2 Jaleel Jamaal Jamal:2 Jamar
    Jamari Jamario Jamel Jamison Jaquan Jarell Jaren Jarius Jarrell Jarvis Javon Jaylen:2 Jaylon Jayden Jermaine
    Jerome Jevon Juwan Kareem Kavon Keandre Keenan Keion Keith Kendrick Kenyon Keon Keshawn Kevon Khalil Kwame
    Lamar:2 Lamont Laquan Latrell Lavar Leon LeShawn Malachi Malik:2 Marcel Markell Marquel Marques Marquis
    Marquise Marlon Maurice:2 Montrell Nehemiah Octavius Omari Orlando Otis Quincy Quintin Quinton Rashad Rashard
    Rasheed Reggie Rodney Rondell Ronnell Roosevelt Shamar Sincere Stephon Sterling Taj Tariq Taurean Tavon
    Terrance Terrell:2 Terrence Tevin Thaddeus Torrey Travon Trayvon Tremaine Trevon Trey:2 Tyquan Tyreek Tyrell
    Tyrese:2 Tyrone Tyshawn Vashon Wendell Winston Xavier:2 Yusuf Zaire Zaid Kendall Marvin Cameron Jordan Marcus:2
    Anthony James Michael Brandon Christopher Kevin Justin Jason Eric Chris Tony Willie Calvin Curtis Larry Jerry
    Byron Clyde Elvin Fletcher Garrick Harlan Ivory Jarrett Kelvin Lonnell Mychal Nolan Percy Rayshawn Roderick
    Sylvester Tremont Ulysses Vernell Wardell""",
    "lituani": """Arvydas Mantas Tomas Lukas Paulius Darius Dovydas Domantas Ignas Jonas Karolis Kęstutis Linas
        Marius Martynas Mindaugas Rokas Rimantas Saulius Šarūnas Tadas Vytautas Žygimantas Gediminas Andrius Arnas
        Aurimas Deividas Donatas Edgaras Eimantas Erikas Gintaras Giedrius Justinas Kazys Laurynas Mantvydas Matas
        Mykolas Nerijus Osvaldas Povilas Ramūnas Renaldas Ričardas Robertas Simas Steponas Tautvydas Vaidas Valdas
        Vilius Virginijus Žydrūnas Artūras Augustas Benas Dainius Egidijus Evaldas Gytis Jurgis Kristupas Modestas
        Rytis Rolandas Sigitas Arūnas Algirdas Audrius Eividas Gvidas Ernestas Julius Kipras Nojus Titas Vakaris""",
    "lettoni": """Jānis Andris Kristaps Mārtiņš Artūrs Edgars Rihards Roberts Dāvis Kārlis Raivis Ainārs Aigars
        Uģis Valdis Juris Pēteris Toms Rolands Reinis Aivis Armands Arvis Dairis Gatis Ivars Kaspars Krišjānis
        Mareks Matīss Oskars Ralfs Rūdolfs Sandis Uldis Vilnis Zigmārs Aleksejs Dmitrijs Andrejs Sergejs Vitālijs
        Nauris Klāvs Ernests Ingus Lauris Kristers Haralds Emīls Markuss Mikus Ritvars""",
    "estoni": """Martin Kristjan Rain Siim Tanel Janar Kaspar Rasmus Sten Mihkel Märt Priit Tarmo Raido Rauno Kristo
        Andres Indrek Margus Gert Ain Aivar Erki Hendrik Jaan Joonas Karl Kert Lauri Madis Marek Mattias Oliver Ott
        Peeter Rene Risto Robin Silver Taavi Tõnis Urmas Valdo Villu Henri Kaarel Markus Rasmus Sander Tristan""",
    "sudsudanesi": """Akol Ater Bol Chol Deng Garang Kuol Lual Majok Makur Manyang Mayen Thon Wol Aguer Akec Arop Dut
        Gai Kuany Madut Mabior Ngor Peter John James Joseph Daniel Emmanuel Samuel Simon Stephen Mangok Thiik Ajou
        Bior Dau Kuach Mading Malith Mawien Nhial""",
    "dominicani": """Francisco Juan Rafael Pedro Ramón Luis Manny Yunior Wilfredo Starlin Yohan Eloy Edwin Geraldo
        Anderson Johan Wander Yeison Ronny Félix Ángel Domingo Melvin Héctor Elvis Nelson Wilson Danilo Yoan
        Lázaro Osmany Yordanis Reinier Alexei Yasmany Ernesto Alfredo Yuniel Eliézer Brayan Joel Yandel Amaury""",
    "portoricani": """José Carlos Ángel Luis Javier Alex Christian Jean Gabriel Joel Edwin Héctor Ramón Orlando
        Ricardo Rubén Víctor Iván Jorge Juan Raúl Gilberto Eddie Alfredo Bryan Jaime Gian Isaac Ismael Xavier""",
    "armeni": """Aram Armen Arman Arsen Artur Ashot Davit Edgar Erik Gagik Garik Gevorg Hayk Hovhannes Karen Levon
        Narek Samvel Sargis Tigran Vahe Vardan Varuzhan Gor Hrant Mher Ruben Suren Tatul Vazgen""",
    "azeri": """Elvin Rashad Murad Orkhan Ruslan Farid Elnur Kamran Tural Vugar Anar Emil Ramil Ilkin Nijat Samir""",
    "filippini": """Juan Jose Mark John Paolo Carlo Miguel Rafael Jericho Kiefer Marcio Ramon Arwind Japeth Gabe
        Jayson Christian Ralph Jun Dondon Enrico Roger Vic Benjie Joaquin Dwight Allein Joshua Kevin Matthew""",
    "indonesiani": """Arif Budi Dimas Eko Fajar Hendra Irfan Joko Rizky Agung Bayu Andika Teguh Wahyu Yudha Adi Rian""",
    "mongoli": """Batbayar Ganbold Temuulen Enkhbat Tsogtbaatar Bat-Erdene Munkh-Erdene Ganzorig Altangerel Bilguun""",
    "africani_est": """Brian David Dennis Emmanuel Eric Isaac Kevin Moses Peter Samuel Stephen Victor Juma Baraka
        Abdallah Hamisi Jean-Claude Innocent Patrick Godfrey Geoffrey Ronald Joshua Elvis Collins Wycliffe Edwin""",
    "etiopi": """Yonas Dawit Tesfaye Haile Abel Biniam Daniel Ermias Kidane Mekonnen Robel Samuel Senai Tewolde Yared
        Amanuel Filmon Henok Natnael Yohannes""",
}

# nomi propri che si aggiungono agli elenchi del calcio, in fondo, senza ripetere quelli che ci sono
_NOMI_IN_PIU = {
    "caraibici": """Akeem Courtney Delroy Desmond Everton Garfield Junior Kirk
    Lennox Nigel Omar Orville Shane Shawn Tevin Travis Trevor Wayne Winston Rasheed Dwight Dorian Keron Kerwin
    Jevon Tishawn Jabari Kareem Odell Rondell Shaquan Tariq Trevon Vashawn Dexter Hilton Lionel Neville Sheldon""",
    "croati": """Ivica Mladen Zoran Darko Siniša Stipe Nenad Boris Danijel Marijan
    Bojan Jurica Krunoslav Neven Ozren Roko Sandro Vinko Zlatko Željko Ivo Jure Lovre Mate Mihovil Nikša Pero
    Slaven Tvrtko Vjekoslav Damjan Emanuel Gabrijel Leon Mauro Patrik Teo Vito Antonio Toma""",
    "serbi": """Boban Bojan Dalibor Dragoljub Dražen Duško Đorđije Jovan Kosta Milenko
    Miodrag Momčilo Novica Obrad Pavle Radivoje Ratko Rade Ranko Relja Simo Siniša Spasoje Stevan Svetozar
    Teodor Tihomir Vasilije Velimir Vuk Žarko Željko Živko Igor Dimitrije Mateja Novak Aleksa Vuk Andrej Viktor
    Nebojša Miroslav Borislav Radomir Ljubodrag Milutin Budimir""",
    "sloveni": """Anže Boštjan Damjan Erazem Gašper Grega Klemen Kristjan Luka Marko
    Martin Matic Mitja Nik Primož Samo Sašo Simon Urban Uroš Vid Zoran Žan Bor Lenart Tine Vito Tadej Aleš Dejan""",
    "greci": """Aris Apostolos Athanasios Efstathios Emmanouil Ilias Iraklis Kleanthis
    Leonidas Loukas Miltos Minas Nektarios Nestoras Orestis Prodromos Rafail Stathis Stavros Stefanos Themis
    Thodoris Tryfon Vlasis Yiannis Zisis Achilleas Angelos Chrysostomos Diamantis Filippos Gerasimos Grigoris
    Isidoros Kosmas Lampros Makis Nikiforos Paraskevas Periklis Sakis Takis Tilemachos Vyron Xenofon""",
    "russi": """Boris Eduard Evgeny Gleb Grigory Leonid Lev Makar Mark Miroslav Platon
    Rostislav Semyon Stepan Svyatoslav Taras Tikhon Vasily Vsevolod Yaroslav Arkady Gennady Valentin Vitaly Pyotr
    Savva Yegor Bogdan Demid Elisey Filipp German Ignat Innokenty Kuzma Luka Nazar Prokhor Radomir Rodion""",
    "turchi": """Alper Anıl Arif Ataberk Aykut Baran Batu Bora Buğra Cem Doruk Ege Emir
    Ercan Erkan Fatih Gökay Hüseyin İbrahim İlker Kadir Kemal Koray Levent Melih Metin Murat Nihat Orhan Recep
    Rıdvan Sarp Sedat Serkan Sertaç Şahin Tarık Tayfun Tunç Yiğit Zafer Alperen Berkan Ceyhun Erdem Furkan
    Göktuğ Harun Kaya Mithat Oktay Samet Şehmus Tuna Ufuk""",
    "australiani": """Aaron Adam Andrew Angus Ash Ben Blake Bradley Brodie
    Callum Cameron Chris Corey Darcy Dean Dylan Ethan Fletcher Flynn Hamish Hayden Isaac Jake James Jarrod Jesse
    Joel Kane Kieran Liam Lincoln Logan Matthew Michael Nick Oliver Patrick Reece Rhys Rory Scott Shane Tyson Will
    Xavier Zac Archie Bodie Clancy Darby Ewan Heath Jett Koby Lachie Marley Noah Ollie Tahj Taj""",
    "francesi": """Evan Killian Mathis Nolan Timothé Théo Ilan Jordan Kylian Rudy
    Joffrey Moustapha Sékou Ousmane Isaïa Matthias Yohan Joakim Rodrigue Boris Tony Nando Frank Mickaël""",
}

# cognomi rifatti o nuovi per il basket
_COGNOMI_BASKET = {
    "americani": """Smith:4 Johnson:4 Williams:4 Brown:3 Jones:3 Miller:2 Davis:3 Wilson:2
    Anderson:2 Taylor:2 Thomas:2 Moore:2 Martin:2 Jackson:3 Thompson:2 White:2 Harris:2 Clark Lewis Robinson:2
    Walker:2 Young Allen King Wright Scott Hill Green Adams Baker Nelson Carter Mitchell Roberts Turner Phillips
    Campbell Parker Evans Edwards Collins Stewart Morris Murphy Cook Rogers Morgan Peterson Cooper Reed Bailey Bell
    Kelly Howard Ward Cox Richardson Wood Watson Brooks Bennett Gray James Hughes Price Myers Long Foster Sanders
    Ross Powell Sullivan Russell Jenkins Perry Butler Barnes Fisher Henderson Coleman Simmons Patterson Jordan
    Reynolds Hamilton Graham Wallace Woods Cole West Owens Marshall Ellis Harrison Gibson McDonald Bryant Wells
    Stevens Hunter Hayes Ford Hawkins Webb Grant Spencer Tucker Porter Hunt Black Mason Palmer Daniels Payne Pierce
    Hicks Crawford Boyd Mills Warren Freeman Wagner Knight Rice Bishop Lane Holmes Dunn Willis Stone Austin Andrews
    Armstrong Berry Carroll Duncan Elliott Ferguson Fox Gardner George Hart Hudson Lawrence Matthews Nichols Olson
    Perkins Riley Robertson Shaw Snyder Weaver Burns Gordon Hoffman Jacobs Kennedy Lynch McCoy Medina Wheeler
    Arnold Banks Barker Barrett Bates Beck Bowen Bowman Boyer Bradley Bridges Briggs Buchanan Burgess Burke Burton
    Bush Byrd Caldwell Cannon Carpenter Carr Carson Chambers Chandler Chapman Christensen Cobb Cochran Combs Conley
    Conner Copeland Craig Cummings Cunningham Curry Curtis Dalton Davidson Dawson Day Dean Dennis Dixon Douglas
    Doyle Drake Dudley Duke Dyer Erickson Evans Farmer Fields Fleming Fletcher Floyd Fowler Francis Franklin
    Frazier Fuller Gaines Garner Garrett Gates Gilbert Gill Glover Goodman Goodwin Graves Gregory Griffin Griffith
    Guy Hale Hall Hammond Hampton Hancock Hanson Hardy Harmon Harper Harrington Hartman Harvey Hatfield Haynes
    Hendricks Herring Higgins Hines Hodges Holland Holloway Holt Hopkins Horton Houston Howell Hubbard Huff Humphrey
    Ingram Jefferson Jennings Johnston Keller Kemp Kirby Knox Lamb Lambert Landry Lang Larson Lawson Leonard Lindsey
    Little Logan Love Lowe Lucas Lyons Mack Maddox Malone Mann Manning Marsh Massey Maxwell May McBride McCarthy
    McClain McCormick McDaniel McGee McKenzie McKinney McLaughlin Meyer Middleton Miles Monroe Montgomery Moody
    Morrison Morrow Moss Murray Nash Neal Newman Newton Norman Norris Norton Oliver O'Neal Osborne Owen Page Parks
    Parsons Patrick Patton Pearson Peck Pennington Perez Peters Pittman Poole Pope Potter Powers Pratt Quinn Ramsey
    Randall Ray Reese Reeves Rhodes Richards Riggs Rivers Roach Rowe Russo Salazar Sampson Saunders Savage Schmidt
    Schneider Schultz Sharp Shelton Shepherd Sherman Short Simpson Sims Singleton Slater Sloan Small Solomon
    Sparks Stafford Stanley Steele Stephens Strickland Summers Sutton Swanson Tate Terry Todd Townsend Tyler Vaughn
    Wade Walsh Walters Walton Ware Washington:2 Waters Watkins Watts Webster Welch Whitaker Whitfield Wiggins
    Wilcox Wilkerson Wilkins Willis Wise Wolfe Woodard Workman Wyatt Yates York Abbott Atkins Benson Blackwell
    Blair Booker Boone Bradford Branch Brewer Calhoun Clay Cross Daugherty Dorsey Easley Faulkner Garland Gentry
    Goldberg Hairston Hawthorne Hightower Hollins Jarrett Kincaid Lockhart Mayfield McClendon Merritt Moseley Ogden
    Pettiford Rayford Redd Ridley Sanford Starks Stokes Talbert Truitt Upshaw Vance Whitlock Winfield
    Womack Worthy Bledsoe Beasley Battle Blanton Bolden Bonner Bostic Burrell Carlisle Chatman Crenshaw Dabney
    Darden Dukes Felder Gaither Gamble Grier Haywood Holiday Hooks Ivey Jeter Joyner Lattimore Littlejohn Mabry
    McCray McNeil Mims Moten Outlaw Peoples Pruitt Rainey Royster Session Spears Spruill Swinson Tolliver Tubbs
    Wardlaw Whitley Wingate Witherspoon Kowalski Novak Schultz Becker Fischer Weber Klein Holmes Gallagher
    O'Brien Rossi Marino Ortega Castillo Flores Rivera Morales Kim Nguyen Patel Lindqvist Petersen Brennan Hogan
    Callahan Donovan Flanagan Keane McGrath Nolan O'Connor Regan Sheridan""",
    "afroamericani": """Washington:3 Jefferson:2
    Jackson:3 Johnson:3 Williams:3 Brown:2 Jones:2 Robinson:2 Harris:2 Davis:2 Thomas:2 Moore Taylor Walker Wright
    Scott Green Coleman Simmons Freeman Banks Bryant Hayes Jenkins Butler Brooks Bell Carter Mitchell Grant Gaines
    Booker Blackwell Bolden Bonner Battle Bridges Burrell Chatman Crenshaw Dorsey Dukes Gamble Grier Hairston
    Haywood Hightower Holiday Hollins Ivey Jeter Joyner Lattimore Littlejohn Mabry McCray McNeil Mims Moten Outlaw
    Pettiford Pruitt Rainey Rayford Redd Royster Starks Stokes Tolliver Upshaw Whitley Witherspoon Womack
    Worthy Bledsoe Beasley Dabney Darden Felder Gaither Hooks Session Spears Spruill Swinson Tubbs Wardlaw Wingate
    Ellis Ford Gibson Hunter Lewis Marshall Owens Richardson Sanders Tucker Warren Watkins Wiggins Wilkins Young
    Allen Barnes Boyd Clark Dixon Edwards Fields Franklin Glover Graves Hall Hill Holmes Howard Hudson Jordan King
    Lee Mack Mason McDaniel Murray Nelson Parker Perry Pierce Porter Reed Rivers Roberts Russell Shaw Stephens
    Thompson Turner Ward Watson Wells White Wilson Woods Anderson Armstrong Baker Bowman Carroll Cooper Daniels
    Dawson Douglas Foster Gordon Hamilton Harper Hawkins Henderson Hicks Hopkins Hubbard Ingram James Lawson Little
    Lucas Mann Manning McCoy McKinney Miles Monroe Morris Myers Newton Patterson Payne Powell Ray Rhodes Ross Sims
    Spencer Terry Walton Ware Waters Webb Wheeler Whitaker Wilkerson Williamson Hargrove Lockett Merriweather
    Overton Pickett Quarles Tillman Toliver Vinson Abernathy Alston Ammons Bivens Cofield Dupree Funderburk
    Gilliam Goins Huggins McKnight Mosley Nesbitt Odom Ruffin Shabazz Smalls Strayhorn Thigpen Wimbley""",
    "lituani": """Kazlauskas Jankauskas Petrauskas Stankevičius Vasiliauskas Žukauskas Butkus Paulauskas Urbonas
        Kavaliauskas Balčiūnas Navickas Ramanauskas Ivanauskas Mikalauskas Rimkus Sabaliauskas Šimkus Vaitkus
        Lukoševičius Bernotas Grigas Kairys Adomaitis Baranauskas Bielskis Budrys Černiauskas Daukša Dirgėla
        Gudaitis Gustaitis Jakubauskas Jasiūnas Juknevičius Jurevičius Kalvaitis Kačinskas Kubilius Kuzma
        Lapinskas Lebedys Lukauskas Matulionis Mažeika Narbutas Norkus
        Orlovas Pakalnis Petraitis Pocius Radzevičius Rakauskas Rutkauskas Sakalauskas Savickas Sinkevičius
        Skučas Stasiulis Steponavičius Strazdas Šalkauskas Šeškus Šliogeris Tamulis Tamošiūnas Urbonavičius
        Valančius Vaškelis Venckus Vilkas Zabielskas Žemaitis Žilinskas Andriuškevičius Babrauskas Blažys
        Dambrauskas Galdikas Gedvilas Girdžius Jočys Nemanis
        Ožiūnas Pečiukas Petrulis Sirvydis Vasiliauskas Vilkišius Zdanavičius""",
    "lettoni": """Bērziņš Kalniņš Ozoliņš Jansons Ozols Liepiņš Krūmiņš Balodis Eglītis Zariņš Pētersons Vītols
        Kļaviņš Kārkliņš Vanags Lācis Strautiņš Zvirbulis Siliņš Grīnbergs Āboliņš Ziediņš Dombrovskis Šmits
        Freimanis Lapiņš Rozenbergs Kalējs Feldmanis Jaunzems Krastiņš Miezis Puriņš Skrastiņš         Meiers Upenieks Grauds Ruņģis Vējiņš Avotiņš Bērzs Kronbergs Lūsis Mednis Rudzītis Sproģis Tomsons Vilks
        Zeltiņš Blūms Dārziņš Gailītis Ivanovs Jurkāns Kazāks Laiviņš Mežulis Niedra Petrovs Rubenis Saulītis
        Tālbergs Urbāns Vasiļevskis Zālītis""",
    "estoni": """Tamm Saar Sepp Mägi Kask Kukk Rebane Ilves Pärn Koppel Lepik Kuusk Raudsepp Vaher Kallas Ots Lill
        Kütt Luik Põder Kivi Laur Org Teder Kase Kõiv Lõhmus Mets Paju Rand Soosaar Tamme Uibo Vällik Kuusik Liiv
        Mölder Nõmm Pihl Roos Sild Toom Valk Veski Aavik Jõgi Kangur Kruus Laas Mänd Oja Pukk Ruus Sults Treial
        Vaino Allik Hunt Järv Kaasik Lember Männik Nurk Peterson Raud Sarapuu Tilk Vares""",
    "sudsudanesi": """Deng Garang Bol Majok Malual Akech Mading Kuol Ajak Ayuel Chol Dut Lual Makuei Mayom Ngor Nyok
        Thon Wol Yak Akol Arok Atem Lado Manyang Mawien Riak Agok Mabil Kuany Achiek Bior Maker Diing
        Gatluak Jok Kot Lam Ruot""",
    "dominicani": """de_la_Rosa Encarnación Familia Peralta Polanco Santana Tejada Valdez Almonte Batista Cabrera
        Castillo Guerrero Lantigua Liriano Mejía Mota Núñez Paulino Rosario Severino Soriano Taveras Ventura
        Pimentel Reyes Rodríguez Martínez Pérez Jiménez Feliz Abreu Beltré Cordero Díaz Espinal Frías Gómez
        Hidalgo Lugo Marte Ortiz Pichardo Quezada Ramírez Suero Ureña Vásquez""",
    "armeni": """Grigoryan Harutyunyan Sargsyan Hovhannisyan Khachatryan Vardanyan Petrosyan Karapetyan Gevorgyan
        Hakobyan Mkrtchyan Avetisyan Ghazaryan Manukyan Martirosyan Melkonyan Poghosyan Simonyan Stepanyan Davtyan
        Galstyan Mnatsakanyan Babayan Arakelyan Asatryan Danielyan Mikayelyan Nazaryan Torosyan Zakaryan""",
    "azeri": """Aliyev Mammadov Hasanov Huseynov Guliyev Ismayilov Abbasov Rzayev Babayev Karimov Rahimov Nasirov
        Sultanov Valiyev Jafarov Bayramov""",
    "filippini": """Santos Reyes Cruz Bautista Ocampo Garcia Mendoza Torres Tomas Andrada Castillo Flores Villanueva
        Ramos Castro Rivera Aquino Navarro Salazar Mercado Dela_Cruz De_Leon Manalo Pascual Soriano Lim Tan Co Yap
        """,
    "indonesiani": """Pratama Saputra Wijaya Hidayat Nugroho Kurniawan Santoso Setiawan Gunawan Susanto Halim
        Siregar Simanjuntak Nasution Hutapea Sitorus Lubis Wibowo""",
    "mongoli": """Ganbaatar Bold Batbold Tsend Sukhbaatar Dorj Enkhtuvshin Otgonbayar Erdenebat Purevdorj""",
    "africani_est": """Otieno Ochieng Odhiambo Mwangi Kamau Njoroge Kiprop Kiprotich Wanjala Mutua Musoke Okello
        Ssekandi Mugisha Habimana Niyonzima Uwimana Nshimiyimana Mbwana Massawe Mushi Mrisho Kimaro Onyango Wekesa
        Kipchumba Ndayishimiye Ntwari Byaruhanga Kato""",
    "etiopi": """Tesfay Haile Gebre Mehari Berhane Tekle Kidane Woldemariam Alemu Ghebremedhin Tsegay Yohannes Negash
        Asfaha Habte Abraha Desta Mekonnen Tadesse Zerihun""",
}

# cognomi che si aggiungono agli elenchi del calcio
_COGNOMI_IN_PIU = {
    "slavi_sud": """Jovanović Nikolić Đorđević Ilić Pavlović Stojanović
    Popović Živković Todorović Ristić Lukić Stanković Milošević Simić Kostić Mitrović Obradović Savić Lazić Đukić
    Milenković Radović Vasić Tomić Kovač Zorić Bošković Janković Perić Filipović Dragić Rakić Bogdanović Milić
    Stefanović Marjanović Gajić Mladenović Antić Lalić Krstić Mihajlović Nedeljković Vujić Šarić Mijatović Bjelica
    Radulović Vujović Šćepanović Vučinić Dubljević Bajić Kecman Tadić Bulatović Krivokapić Raičević Dedović
    Matović Vukčević Ćorić Pejić Tošić Mrkonjić Grbić Spasojević Đurić Ivković Kalinić Bogićević Gligorić Grujić
    Jakovljević Jevtić Jočić Kojić Komnenić Kuzmanović Lekić Lončar Maksimović Marinković Milutinović Momčilović
    Nenadović Ostojić Pantelić Petković Prodanović Radisavljević Rašković Rodić Rajković Sekulić Stamenković
    Stevanović Stojković Tasić Trifunović Urošević Vesić Vidić Vlahović Zec Zečević Živanović Bašić Begić Delić
    Hodžić Hadžić Mehmedović Ramić Selimović Avdić Čolić Kurtović Muratović Omerović Šabić Ademović Jukić Bilić
    Brkić Ćosić Galić Grgić Lovrić Mandić Martinović Mikulić Pavić Pranjić Rukavina Šimić Tolić Vidović Vlašić
    Bilan Ćurić Kalember Krstanović Mrđen Ninković Smiljanić Topić Vranješ Žižić Bjelić Gavrić
    Lučić Marinović Nakić Oreb Skelin Tabak Zupčić Čubrilo Dobrić Jerković""",
    "sloveni": """Bizjak Hribar Kavčič Kern Kolar Koren Kozole Lesjak Lipovšek
    Majcen Mavrič Medved Oblak Pečnik Perko Pirc Rozman Sever Skubic Štrukelj Tomažič Urbanc Vovk Zorko Žagar
    Blažič Čeh Dolenc Erjavec Ferjan Gorenc Hočevar Jereb Kastelic Lavrič Mežnar Murn Primožič Rupnik Šuštar""",
    "greci": """Pappas Galanis Karagiannis Alexiou Christodoulou Dimitriou
    Ioannou Kotsiras Lazaridis Makris Mavridis Michailidis Nikolaou Panagiotopoulos Papanikolaou Pavlidis Petridis
    Sarantis Stavropoulos Theodorou Triantafyllou Tsakalidis Vlachos Angelopoulos Apostolou Athanasiou Chatzis
    Daskalakis Economou Fragkos Gerakaris Gkikas Kanellopoulos Karalis Kavvadas Kokkinos Kontos Kostopoulos
    Kyriakou Lambrou Manolas Marinos Mitropoulos Moraitis Nikas Panagiotou Papadimitriou Papazoglou Raptis Samaras
    Sideris Stathopoulos Tsiamis Vasilakis Xanthopoulos Zografos Alexandropoulos Andreou Charalambous Diamantopoulos
    Efthymiou Gavalas Kalogeropoulos Karamanos Koutsoukos Lymperopoulos Mantzouranis Oikonomidis Pagonis Rallis
    Siskos Tzanakis Vergos Zervas""",
    "russi": """Lebedev Kozlov Pavlov Semenov Golubev Vinogradov Bogdanov Vorobyov
    Belyaev Tarasov Belov Komarov Orlov Kiselyov Makarov Andreyev Kovalyov Ilyin Gusev Titov Kuzmin Kudryavtsev
    Baranov Kulikov Alekseyev Stepanov Yakovlev Sorokin Sergeyev Romanov Zakharov Borisov Korolyov Gerasimov
    Ponomaryov Grigoryev Lazarev Medvedev Yershov Nikitin Sobolev Ryabov Polyakov Tsvetkov Danilov Zhukov Frolov
    Zhuravlev Nikolayev Krylov Maksimov Sidorov Osipov Belousov Fedotov Yegorov Matveyev Bobrov Dmitriyev Kalinin
    Anisimov Antonov Timofeyev Nikiforov Veselov Filippov Markov Bolshakov Mironov Aleksandrov Konovalov Kazakov
    Yefimov Denisov Gromov Fomin Davydov Melnikov Shcherbakov Kolesnikov Karpov Afanasyev Vlasov Maslov Isakov
    Tikhonov Gavrilov Rodionov Kotov Bykov Zuev Tretyakov Panov Rybakov Abramov Voronov Arkhipov Trofimov Martynov
    Chernov Nazarov Lukin Potapov Naumov Vorontsov Yermakov Drozdov Ignatyev Savin Loginov Kirillov Moiseyev
    Prokhorov Nesterov Kharitonov Laptev Ustinov Sharov """,
    "turchi": """Akın Akbaş Aktaş Altın Ateş Avcı Bayram Bozkurt Bulut Coşkun Çakır
    Çetin Demirci Erdem Eren Erol Güler Güneş Gür Işık Kara Karaca Kaplan Keskin Koç Korkmaz Kurt Kuş Metin Oral
    Özcan Özer Özkan Polat Sarı Savaş Sönmez Taş Tekin Toprak Türk Uçar Ünal Uysal Yalçın Yavuz Yazıcı Yiğit
    Yüksel Zengin Acar Akgün Alkan Arıkan Ayhan Balcı Başaran Bilgin Duman Durmaz Ekinci Erkan Gündoğdu Karakaya
    Kocabaş Kılınç Oğuz Önal Sezer Şen Tunç Turan Tuncer Yaman Yıldızoğlu Akyol Aydoğan Bilgiç Cansız Dinçer
    Ertürk Gümüş Kahraman Mutlu Sağlam Soylu Tüfekçi Yurt""",
    "australiani": """Walker King Wright Robinson Thompson Hall Clarke Lee
    Harris Ryan Kelly Mitchell Young Campbell Wood Roberts Edwards Turner Hughes Morris Murray Stewart Scott Watson
    Collins Baker Cooper Green Hill Kennedy Lewis Marshall Moore Phillips Russell Ward Bell Bennett Carter Davies
    Evans Fraser Grant Hunter Jackson Johnston Lawson McDonald McKenzie Morgan Nicholson O'Brien Parker Reid
    Richards Shaw Simpson Sullivan Wallace Webb West Wilkinson Barlow Hodgson     Petrie Rigby Trimble Vickers Wheeler Yaxley""",
}

NOMI = {**{k: _unisci(v, _NOMI_IN_PIU.get(k, "")) for k, v in _NOMI_CALCIO.items()},
        **{k: _elenco(v) for k, v in _NOMI_BASKET.items()}}
COGNOMI = {**{k: _unisci(v, _COGNOMI_IN_PIU.get(k, "")) for k, v in _COGNOMI_CALCIO.items()},
           **{k: _elenco(v) for k, v in _COGNOMI_BASKET.items()}}
assert set(_NOMI_IN_PIU) <= set(_NOMI_CALCIO) and set(_COGNOMI_IN_PIU) <= set(_COGNOMI_CALCIO)

# sillabe dei nomi coreani: due, unite da un trattino (Min-jae, Seung-woo...)
SILLABE_COREANE = (("Min Seung Ji Hyun Jun Sung Dong Jae Young Woo Tae Sang Hyeon Joon Ki Chang Kyung Jin Hoon Do "
                    "Yeon Ho Myung In Su Han Il Gyu Won Se Hee Yong Jong Byung Kang Eun Hwan Bum Chan Moon Kwang "
                    "Jeong Yu Si Hyo Ui Bo Ga Da Hae Na").split(),
                   ("woo jae ho hyun min jun hoon soo sung young jin won gyu seok hwan bin yeop ki cheol sik beom "
                    "wook kyu il chan hun joon han yeon ung hyuk taek oh gu su seong ryong geun pyo dae ik ha "
                    "kwon rim").split())

# ------------------------------------------------------------------ nazioni
# origine: (peso, nomi, cognomi, stile). Stili: "nc" nome e cognome, "ispanico" a volte due cognomi,
# "brasile" a volte un soprannome o un nome solo, "corea" e "cina" cognome prima del nome.
NAZIONI = {
    "Brasile": (1.0, [(1.0, "brasiliani", "brasiliani", "brasile")]),
    "Argentina": (1.5, [(0.62, "rioplatensi", [(0.6, "ispanici"), (0.3, "rioplatensi"), (0.1, "baschi_catalani")], "ispanico"),
                         (0.38, "rioplatensi", "italiani", "nc")]),
    "Italia": (4.0, [(0.93, "italiani", "italiani", "nc"), (0.04, "africani_ovest", "africani_sen", "nc"),
                     (0.03, "rioplatensi", "italiani", "nc")]),
    "Spagna": (4.0, [(0.95, "spagnoli", [(0.8, "ispanici"), (0.2, "baschi_catalani")], "ispanico"),
                     (0.05, "africani_ovest", "africani_sen", "nc")]),
    "Francia": (3.5, [(0.58, "francesi", "francesi", "nc"), (0.15, "magrebini", "magrebini", "nc"),
                      (0.12, "africani_ovest", "africani_mali", "nc"), (0.08, "africani_centro", "africani_centro", "nc"),
                      (0.04, "portoghesi", "portoghesi", "nc"), (0.03, "francesi", "italiani", "nc")]),
    "Inghilterra": (0.8, [(0.8, "inglesi", "inglesi", "nc"), (0.09, "caraibici", "inglesi", "nc"),
                          (0.07, "nigeriani", "africani_ing", "nc"), (0.04, "irlandesi", "irlandesi", "nc")]),
    "Germania": (2.0, [(0.8, "tedeschi", "tedeschi", "nc"), (0.08, "turchi_germania", "turchi", "nc"),
                       (0.05, "croati", "slavi_sud", "nc"), (0.04, "polacchi", "polacchi", "nc"),
                       (0.03, "ghanesi", "ghanesi", "nc")]),
    "Paesi Bassi": (0.6, [(0.82, "olandesi", "olandesi", "nc"), (0.08, "magrebini", "magrebini", "nc"),
                          (0.1, "caraibici", "olandesi", "nc")]),
    "Portogallo": (0.3, [(0.9, "portoghesi", "portoghesi", "nc"), (0.1, "africani_centro", "portoghesi", "nc")]),
    "Belgio": (0.6, [(0.48, "fiamminghi", "fiamminghi", "nc"), (0.28, "francesi", "francesi", "nc"),
                     (0.14, "africani_centro", "africani_centro", "nc"), (0.1, "magrebini", "magrebini", "nc")]),
    "Uruguay": (0.1, [(0.65, "rioplatensi", [(0.55, "ispanici"), (0.45, "rioplatensi")], "ispanico"),
                       (0.35, "rioplatensi", "italiani", "nc")]),
    "Croazia": (2.0, [(1.0, "croati", "slavi_sud", "nc")]),
    "Serbia": (3.5, [(1.0, "serbi", "slavi_sud", "nc")]),
    "Bosnia ed Erzegovina": (0.6, [(0.7, "bosniaci", "slavi_sud", "nc"), (0.3, "croati", "slavi_sud", "nc")]),
    "Slovenia": (1.5, [(1.0, "sloveni", "sloveni", "nc")]),
    "Polonia": (0.6, [(1.0, "polacchi", "polacchi", "nc")]),
    "Scozia": (0.1, [(1.0, "scozzesi", "scozzesi", "nc")]),
    "Galles": (0.1, [(0.7, "gallesi", "gallesi", "nc"), (0.3, "inglesi", "inglesi", "nc")]),
    "Repubblica d'Irlanda": (0.1, [(1.0, "irlandesi", "irlandesi", "nc")]),
    "Irlanda del Nord": (0.1, [(0.6, "irlandesi", "irlandesi", "nc"), (0.4, "inglesi", "scozzesi", "nc")]),
    "Danimarca": (0.1, [(0.92, "danesi_norvegesi", "danesi_norvegesi", "nc"), (0.08, "africani_ovest", "africani_sen", "nc")]),
    "Norvegia": (0.1, [(0.92, "danesi_norvegesi", "danesi_norvegesi", "nc"), (0.08, "magrebini", "magrebini", "nc")]),
    "Svezia": (0.1, [(0.85, "svedesi", "svedesi", "nc"), (0.08, "bosniaci", "slavi_sud", "nc"),
                     (0.07, "egiziani", "magrebini", "nc")]),
    "Finlandia": (0.1, [(1.0, "finlandesi", "finlandesi", "nc")]),
    "Islanda": (0.1, [(1.0, "islandesi", "islandesi", "nc")]),
    "Svizzera": (0.1, [(0.58, "tedeschi", "tedeschi", "nc"), (0.2, "francesi", "francesi", "nc"),
                       (0.1, "italiani", "italiani", "nc"), (0.12, "bosniaci", "slavi_sud", "nc")]),
    "Austria": (0.1, [(0.85, "tedeschi", "tedeschi", "nc"), (0.15, "croati", "slavi_sud", "nc")]),
    "Repubblica Ceca": (0.5, [(1.0, "cechi", "cechi", "nc")]),
    "Slovacchia": (0.1, [(1.0, "cechi", "cechi", "nc")]),
    "Ungheria": (0.1, [(1.0, "ungheresi", "ungheresi", "nc")]),
    "Romania": (0.1, [(1.0, "rumeni", "rumeni", "nc")]),
    "Bulgaria": (0.1, [(1.0, "bulgari", "bulgari", "nc")]),
    "Grecia": (3.0, [(1.0, "greci", "greci", "nc")]),
    "Turchia": (2.5, [(1.0, "turchi", "turchi", "nc")]),
    "Russia": (2.0, [(1.0, "russi", "russi", "nc")]),
    "Ucraina": (0.5, [(1.0, "ucraini", "ucraini", "nc")]),
    "Messico": (0.4, [(1.0, "messicani", "messicani", "ispanico")]),
    "Colombia": (0.1, [(1.0, "andini", [(0.55, "andini"), (0.45, "ispanici")], "ispanico")]),
    "Cile": (0.1, [(0.9, "cileni", [(0.6, "cileni"), (0.4, "ispanici")], "ispanico"), (0.1, "cileni", "italiani", "nc")]),
    "Paraguay": (0.1, [(1.0, "rioplatensi", [(0.6, "paraguaiani"), (0.4, "ispanici")], "ispanico")]),
    "Perù": (0.1, [(1.0, "andini", [(0.4, "andini"), (0.6, "ispanici")], "ispanico")]),
    "Ecuador": (0.1, [(1.0, "andini", [(0.6, "andini"), (0.4, "ispanici")], "ispanico")]),
    "Venezuela": (0.1, [(0.85, "andini", [(0.5, "andini"), (0.5, "ispanici")], "ispanico"), (0.15, "andini", "italiani", "nc")]),
    "Costa Rica": (0.1, [(1.0, "messicani", "messicani", "ispanico")]),
    "Stati Uniti": (30.0, [(0.46, "americani", "americani", "nc"),
                          (0.38, "afroamericani", [(0.6, "afroamericani"), (0.4, "americani")], "nc"),
                          (0.07, "messicani", "messicani", "nc"), (0.04, "nigeriani", "nigeriani", "nc"),
                          (0.03, "caraibici", "americani", "nc"), (0.02, "ghanesi", "ghanesi", "nc")]),
    "Canada": (2.0, [(0.5, "americani", "americani", "nc"), (0.15, "afroamericani", "americani", "nc"),
                     (0.15, "francesi", "francesi", "nc"), (0.1, "caraibici", "inglesi", "nc"),
                     (0.05, "nigeriani", "nigeriani", "nc"), (0.05, "ghanesi", "ghanesi", "nc")]),
    "Australia": (1.5, [(1.0, "australiani", "australiani", "nc")]),
    "Nigeria": (0.6, [(1.0, "nigeriani", "nigeriani", "nc")]),
    "Ghana": (0.1, [(1.0, "ghanesi", "ghanesi", "nc")]),
    "Senegal": (0.4, [(1.0, "africani_ovest", "africani_sen", "nc")]),
    "Mali": (0.1, [(1.0, "africani_ovest", "africani_mali", "nc")]),
    "Costa d'Avorio": (0.1, [(1.0, "ivoriani", "africani_ci", "nc")]),
    "Camerun": (0.4, [(1.0, "africani_centro", "africani_centro", "nc")]),
    "RD Congo": (0.1, [(1.0, "africani_centro", "africani_centro", "nc")]),
    "Marocco": (0.1, [(1.0, "magrebini", "magrebini", "nc")]),
    "Algeria": (0.1, [(1.0, "magrebini", "magrebini", "nc")]),
    "Tunisia": (0.1, [(1.0, "magrebini", "magrebini", "nc")]),
    "Egitto": (0.1, [(1.0, "egiziani", "egiziani", "nc")]),
    "Giappone": (0.3, [(1.0, "giapponesi", "giapponesi", "nc")]),
    "Corea del Sud": (0.1, [(1.0, None, "coreani", "corea")]),
    "Iran": (0.1, [(1.0, "persiani", "persiani", "nc")]),
    "Arabia Saudita": (0.1, [(1.0, "arabi", "arabi", "nc")]),
    "Qatar": (0.1, [(1.0, "arabi", "arabi", "nc")]),
    "Iraq": (0.1, [(1.0, "arabi", "arabi", "nc")]),
    "Sudafrica": (0.1, [(0.75, "sudafricani", "sudafricani", "nc"), (0.25, "inglesi", "sudafricani", "nc")]),
    "Israele": (1.0, [(0.85, "ebrei", "ebrei", "nc"), (0.15, "arabi", "arabi", "nc")]),
    "Albania": (0.1, [(1.0, "albanesi", "albanesi", "nc")]),
    "Georgia": (0.5, [(1.0, "georgiani", "georgiani", "nc")]),
    "Montenegro": (0.6, [(1.0, "serbi", "slavi_sud", "nc")]),
    "Macedonia del Nord": (0.3, [(0.75, "macedoni", "macedoni", "nc"), (0.25, "albanesi", "albanesi", "nc")]),
    "Cina": (0.5, [(1.0, "cinesi", "cinesi", "cina")]),
    "Bolivia": (0.1, [(1.0, "andini", [(0.5, "andini"), (0.5, "ispanici")], "ispanico")]),
    "Honduras": (0.1, [(0.85, "messicani", "messicani", "ispanico"), (0.15, "caraibici", "messicani", "nc")]),
    "Panama": (0.1, [(0.7, "messicani", "messicani", "ispanico"), (0.3, "caraibici", "messicani", "nc")]),
    "El Salvador": (0.1, [(1.0, "messicani", "messicani", "ispanico")]),
    "Giamaica": (0.1, [(1.0, "caraibici", "inglesi", "nc")]),
    "Haiti": (0.1, [(1.0, "haitiani", "haitiani", "nc")]),
    "Capo Verde": (0.1, [(1.0, "portoghesi", "portoghesi", "nc")]),
    "Angola": (0.1, [(1.0, "portoghesi", [(0.6, "portoghesi"), (0.4, "africani_centro")], "nc")]),
    "Guinea": (0.1, [(1.0, "africani_ovest", "guineani", "nc")]),
    "Burkina Faso": (0.1, [(1.0, "africani_ovest", "burkinabe", "nc")]),
    "Togo": (0.1, [(1.0, "togolesi", "togolesi", "nc")]),
    "Gabon": (0.1, [(1.0, "africani_centro", "gabonesi", "nc")]),
    "Nuova Zelanda": (0.3, [(1.0, "inglesi", "australiani", "nc")]),
    # paesi del basket che il calcio non aveva (LEG027)
    "Lituania": (1.5, [(1.0, "lituani", "lituani", "nc")]),
    "Lettonia": (0.5, [(0.85, "lettoni", "lettoni", "nc"), (0.15, "russi", "russi", "nc")]),
    "Estonia": (0.3, [(0.85, "estoni", "estoni", "nc"), (0.15, "russi", "russi", "nc")]),
    "Sudan del Sud": (0.1, [(1.0, "sudsudanesi", "sudsudanesi", "nc")]),
    "Repubblica Dominicana": (0.2, [(1.0, "dominicani", [(0.5, "dominicani"), (0.5, "ispanici")], "ispanico")]),
    "Porto Rico": (0.2, [(0.6, "portoricani", "ispanici", "ispanico"), (0.4, "americani", "ispanici", "nc")]),
    "Cuba": (0.1, [(1.0, "dominicani", "ispanici", "ispanico")]),
    "Armenia": (0.1, [(1.0, "armeni", "armeni", "nc")]),
    "Azerbaigian": (0.1, [(1.0, "azeri", "azeri", "nc")]),
    "Filippine": (0.1, [(1.0, "filippini", "filippini", "nc")]),
    "Indonesia": (0.1, [(1.0, "indonesiani", "indonesiani", "nc")]),
    "Mongolia": (0.1, [(1.0, "mongoli", "mongoli", "nc")]),
    "Kenya": (0.1, [(1.0, "africani_est", "africani_est", "nc")]),
    "Eritrea": (0.1, [(1.0, "etiopi", "etiopi", "nc")]),
    "Bahamas": (0.1, [(0.7, "caraibici", "inglesi", "nc"), (0.3, "afroamericani", "afroamericani", "nc")]),
    "Suriname": (0.1, [(1.0, "caraibici", "olandesi", "nc")]),
}

# Paesi senza elenchi propri: prendono i nomi da quelli di un paese vicino per lingua (LEG027). La nazione resta la loro.
SIMILI = {
    "Repubblica Democratica del Congo": "RD Congo", "Repubblica del Congo": "RD Congo",
    "Repubblica Centrafricana": "RD Congo", "Guinea Equatoriale": "Gabon", "Irlanda": "Repubblica d'Irlanda",
    "Regno Unito": "Inghilterra", "Bielorussia": "Russia", "Kazakistan": "Russia", "Uzbekistan": "Russia",
    "Moldavia": "Romania", "Kosovo": "Albania", "Libano": "Arabia Saudita", "Giordania": "Arabia Saudita",
    "Bahrein": "Arabia Saudita", "Sudan": "Arabia Saudita", "Ciad": "Arabia Saudita", "Libia": "Marocco",
    "Liberia": "Ghana", "Sierra Leone": "Ghana", "Gambia": "Senegal", "Benin": "Togo", "Guinea-Bissau": "Angola",
    "Cipro": "Grecia", "Lussemburgo": "Belgio", "Andorra": "Spagna", "Zimbabwe": "Sudafrica", "Uganda": "Kenya",
    "Tanzania": "Kenya", "Ruanda": "Kenya", "Etiopia": "Eritrea", "Nicaragua": "Messico", "Guatemala": "Messico",
    "Antigua e Barbuda": "Giamaica", "Belize": "Giamaica", "Trinidad e Tobago": "Giamaica", "Guyana": "Giamaica",
    "Saint Vincent e Grenadine": "Giamaica", "Santa Lucia": "Giamaica", "Dominica": "Giamaica",
    "Isole Vergini americane": "Giamaica", "Barbados": "Giamaica", "Taiwan": "Cina",
}
assert all(v in NAZIONI for v in SIMILI.values()) and not set(SIMILI) & set(NAZIONI)
_ELENCO_NAZIONI = list(NAZIONI)
_PESI_NAZIONI = [NAZIONI[n][0] for n in _ELENCO_NAZIONI]


def normalizza(nome):
    """Forma per confrontare i nomi: senza accenti, minuscole, spazi singoli."""
    s = unicodedata.normalize("NFKD", str(nome))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower().replace("-", " ").replace("'", "")
    return " ".join(s.split())


_CUMULATI = {}


def _scegli(rnd, voci):
    pronti = _CUMULATI.get(id(voci))
    if pronti is None:
        totale, cumulati = 0.0, []
        for _, peso in voci:
            totale += peso
            cumulati.append(totale)
        pronti = _CUMULATI[id(voci)] = ([v for v, _ in voci], cumulati)
    return rnd.choices(pronti[0], cum_weights=pronti[1])[0]


def nazione_casuale(rnd):
    return rnd.choices(_ELENCO_NAZIONI, weights=_PESI_NAZIONI)[0]


def _cognome(rnd, cognomi):
    """cognomi: un elenco, oppure più elenchi con il loro peso [(peso, elenco), ...]."""
    if not isinstance(cognomi, str):
        cognomi = rnd.choices([c for _, c in cognomi], weights=[p for p, _ in cognomi])[0]
    return _scegli(rnd, COGNOMI[cognomi])


def _componi(rnd, nomi, cognomi, stile):
    if stile == "corea":
        a, b = SILLABE_COREANE
        return f"{_cognome(rnd, cognomi)} {rnd.choice(a)}-{rnd.choice(b)}"
    if stile == "cina":   # cognome prima del nome
        return f"{_cognome(rnd, cognomi)} {_scegli(rnd, NOMI[nomi])}"
    nome, cognome = _scegli(rnd, NOMI[nomi]), _cognome(rnd, cognomi)
    if stile == "brasile":
        x = rnd.random()
        if x < 0.1:
            return _scegli(rnd, COGNOMI["soprannomi_br"])
        if x < 0.2 and " " not in nome:
            return nome
    if stile == "ispanico" and rnd.random() < 0.12:
        secondo = _cognome(rnd, cognomi)
        if secondo != cognome:
            cognome = f"{cognome} {secondo}"
    return f"{nome} {cognome}"


def conosciuta(nazione):
    """Vero se la nazione ha elenchi di nomi, propri o di un paese simile (SIMILI)."""
    return nazione in NAZIONI or nazione in SIMILI


def genera(rnd, nazione=None, vietati=frozenset(), usati=None, tentativi=40):
    """(nome, nazione): nome verosimile per la nazione (casuale se None; quelle di SIMILI prendono i nomi dal paese
    simile), diverso da quelli vietati e già usati (insiemi di forme normalizzate; `usati` si aggiorna)."""
    nazione = nazione or nazione_casuale(rnd)
    origini = NAZIONI[SIMILI.get(nazione, nazione)][1]
    nome = chiave = None
    pesi = [o[0] for o in origini]
    for _ in range(tentativi):
        _, nomi, cognomi, stile = origini[rnd.choices(range(len(origini)), weights=pesi)[0]] if len(origini) > 1 else origini[0]
        nome = _componi(rnd, nomi, cognomi, stile)
        chiave = normalizza(nome)
        if chiave not in vietati and (usati is None or chiave not in usati):
            break
    if usati is not None:
        usati.add(chiave)
    return nome, nazione
